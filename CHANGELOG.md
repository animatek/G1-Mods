# Changelog

Everything that changes in G1-Mods, newest first. Every change that goes into the repo gets its
line here, in the same commit (see `CLAUDE.md`).

## 2026-12-30

- [Repo] Claude, requested by Javier: the shared-log rule in `CLAUDE.md` cut to one line. Text only.

## 2026-12-22

- [Merge] Claude: **four of Fredrik's branches into `main`**: `next` (ChainVCA, Lorenz's Rst), `module-texts` (#25,
  part of #26), `panel-random` (#24) and `click-scan` (#43). Conflicts only in CHANGELOG, NOTES and the comment of the
  3.03b's `TICK_READ` line, which both sides had fixed the same way. `curves.bin` made again with ChainVCA in the tree:
  the same bytes (a mixer stays out of the random). Checked: the whole suite with
  `G1_REGPOISON=a5a5a5a5 G1_HANGCHECK=1` passes on the rack (68 checks, run in parallel copies), `panel.m68k` assembled
  again gives the same bytes, NME's tests pass with the layer. On the Micro (emulator only) what failed before still
  does: `circles.pch` and one of Reverb's cases. Not on a real G1.
- [Fix] Claude: **Lorenz's LED follows X again**. Rst put two words before x (version 0.2.0) and the LED still read word 3,
  now x's start, a constant above 0: always lit. It reads word 5. Found by check_leds, which passes now, as does
  check_lorenz.
- [Tests] Claude: **check_micro's "$1E8000-$1EFEE5 written" can be a false alarm**: it is the OS's stack, which goes some
  30 bytes lower (to $1EFEC5) when an interrupt falls on the upload. Which run sees it depends on `G1_BOOTMS`: this tree
  at 4000 and 4333, `main` before this merge at 4333, neither at 4100. The test is unchanged; run with 4100 here.

## 2026-12-18

- [Build] Claude: **the 3.03b builds again** after micro-midi (0e3c836): the poll gate translated `TICK_READ` with
  `osa()` for every target, and the 3.03b's table does not hold it (it is at the same place in both racks' OS), so
  `patch_rom.py all+panel` on the 3.03b stopped at "$1008B8 is not known in the 3.03b". Now only the Micro's is
  translated. Checked: the 3.03b's and the 3.03's `all+panel` byte for byte as R25's; with the 3.03b at hand and
  `G1_REGPOISON=a5a5a5a5 G1_HANGCHECK=1`, check_live_add, check_morph, check_panel_frames and check_panel OK.

## 2026-12-17

- [Docs] zombieFredrik, Claude: README's credits name Fredrik beside Javier. Checked: text only.
- [Modules] zombieFredrik, Claude: **ChainVCA** (frame8 46): a VCA as one link of a chain mixer, Out = Chain +
  In g, g gliding (Slew) to Offset + 4 CV amt CV held to 0..1, so a gate or a full unipolar CV opens it and a CV
  below 0 closes it. The block for a VCA mixer, a VCA matrix and a sequential switch matrix (a wish from the
  Facebook group), with `chainvca-ssm.pch` as the switch matrix: a Counter8 stepping four links. 17 cycles, no
  stall. Checked: check_chainvca (9 cases), the SSM patch's pitches in turn (262, 330, 392, 523 Hz, no gap).
  Not on a real G1.
- [Modules] zombieFredrik, Claude: **Lorenz gets Rst** (input 1, logic; version 0.2.0): a rising edge puts x, y, z and
  their low words back where they start (x 0.1, the rest 0), so with In silent and the knobs where they were the path
  is the same after every reset: a chaotic phrase that repeats on a clock. Rst's last value and x's start lie
  right before y, so r2 reads and keeps them in the parallel moves of the edge test (Strike's); the six writes
  behind one branch. 80 -> 100 cycles on the dearest way (the edge's; a first version with displaced reads and
  writes took 108), two X words more (19), Rho, Sigma and Level's words two on. Leaving the low words out would
  save 6, but the path then parts after about a second (0.36 at Rate 90): kept. NME's layer has the new jack (NME branch `lorenz-reset`). Checked: check_lorenz (every case as
  before; Rst from an LFOA's sine: X after each edge the same as after the first, 0.0 apart over 0.2 s; without Rst
  0.28), check_web_bundle, check_nme_data against the NME branch's layer. Not on a real G1.
- [Build] Claude: **the 3.03b builds again** (`patch_rom.py ... 1-clavia-303b-os.bin`, the R images' recipe): the
  Micro's poll gate had TICK_READ go through `osa()`, which the 3.03b does not know ($1008B8 is at one place in the
  rack's and the 3.03b's OS), and the build stopped. Now only the Micro's is moved. Checked: R25's recipe from this
  tree gives R25 byte for byte (sha256 a315d5bd81b977f8...). The micro-midi check had built from the rack ROM only.
- [Micro] zombieFredrik, Claude: **Note Out, Ctrl Send and KnobCV on the Micro Modular**, so the Micro has every
  module the rack has (56 types). Their hooks found in the Micro's OS by the code around them (the main loop's
  call `$100B38`, the MIDI parser `$10EB14`, the MIDI OUT queue `$1569C0`, the parameter apply `$106D40`; the
  alignment had the call wrong); the polls assembled a second time for one DSP and one slot (`--defsym MICRO=1`,
  `*_poll-micro.m68k`); the poll gate on the Micro too (TICK_READ is relocated now). check_micro leaves the polls'
  state and the gate's tick out of "the package unchanged" and judges a MIDI-only patch by its messages;
  check_ctrl_send counts Send's edges over 8 s; check_unknown_type uses a Micro build without Ctrl Send.
  Checked: the rack's all+panel byte for byte as before; in the Micro model the three modules' checks, check_micro
  (OK, rack reference `all`), check_unknown_type (6 of 6). Not on a real Micro.
- [docs] zombieFredrik, Claude: **Monk's Head and Op4's Bright say what they do** (#25, #26). Monk: Head 0 puts the
  formants at three quarters (monk.asm multiplies each formant's angle by it), which sounds like a bigger head, so
  the tip is now "Head up for a child or a mouse, down for a giant", and the about and the knob's text say which way
  is bigger. Op4: Bright scales the algorithm's six ways between the operators (op4.asm, [11] and on), not operator
  4's Feedback nor In 1-4; the about and the knob's text say so. Text only; the DSP question in #26 is apart.
  Checked: both module.json parse.
- [panel] zombieFredrik, Claude: **the random moves Op4's algorithm too** (Byte's formula moved already): a random
  that changes what a voice is, is the point. `algorithm` out of `MODS_SETUP`; curves.bin and panel.m68k made
  again (one byte differs). Checked: check_panel PANEL OK, check_panel_frames OK, check_web_bundle ALL OK.
- [panel] zombieFredrik, Claude: **the panel's random moves the frames' variants too** (issue #24). Assign +
  Up/Down ("Random N") skipped every module of ours that is a frame's variant: `rand1` left a type of 128 or more
  alone because `curves.bin` had a bit for types 0-127 only. `curves.bin` is now 32 bytes of bits (types 0-255),
  `rand1` drops its skip and reads the entries at `curves+32`; `make_curves.py` takes our modules from their own
  folders (`nme-modules.xml`, under the type the OS knows them by, a variant's own parameters only, so the frame's
  padding never moves) and only Clavia's `modules.xml` from NME's data. Setup stays put: the stock rules (switches,
  modes, Out...) plus, for ours, bank, phrase, path, knob and algorithm with the pattern set-up as before (Wave's
  bank, Speak's phrase, Cartesian's path and buttons, KnobCV's knob, Op4's algorithm). Types 0-127: the same bits
  and entries. Package +214 bytes (52,548 in `all+panel`); rack only, as the panel is (the Micro's `all` builds as
  before). Checked in G1-Emu (`G1_REGPOISON=a5a5a5a5 G1_HANGCHECK=1`): `check_panel_frames.py` (now: randoms 1-3
  move Fold's and TZFM's free parameters, never Fold's Out and Mode nor the padding, all within NME's maxima),
  check_panel PANEL OK, check_web_bundle ALL OK, check_live_add OK, check_morph OK (on G1-Emu's main build:
  the hptrace bench has no G1_PREPRESS 'e' step and does not say so, so its "morph taken off" cases fail there);
  random 3 of `both.pch` and a patch file with its values play the same (RMS 0.0699 both); randoms 1, 2, 3 and 5
  of SimpleOSC and the Random's patch are the same bytes as before. NOTES, "The random and the frames' variants".
- [tools] zombieFredrik, Claude: **`tools/click_scan.py`**, from Fredrik's work repo (#43): renders patches in G1-Emu
  (or reads WAVs) and reports per output the one-sample jumps above a quarter of the peak and the second-difference
  outliers, isolated (a click) or dense (the wave's own shape); exit 0 clean, 1 clicks, 2 a render failed. The bench
  and the ROM are found as the modules' checks find them (G1_BENCH_BIN, G1_EMU_BUILD, ../G1-Emu), the NME data
  defaults to out/nme-data/modules.xml. Checked: on R25 it finds the String's plucks (isolated) and calls Strike's
  wave dense, as in the work repo.

## 2026-12-16

- [Tests] Claude: **`check_micro.py` counts only modules with a type of their own.** A frame's variant (Fredrik's
  modules since R6) has no `type` in its `module.json` and is left out of the Micro with its frame; the test
  stopped at a `KeyError`. Only seen with the Micro's OS at hand (without it the test skips itself). Checked:
  the whole suite on R6 with `G1_REGPOISON=a5a5a5a5 G1_HANGCHECK=1`, ALL OK, and `check_micro.py` OK.
- [Docs] Javier, Claude: **how changes are merged and releases made**, in `CONTRIBUTING.md` ("Merging and
  releases"): `main` only by pull request (a maintainer may merge their own), a release only when both
  maintainers agree, numbered R1, R2… by the project (following Fredrik's Key images) and tagged `R<n>`, with
  `G1-Mods R<n>` on the start screen, and only after the full suite with `G1_REGPOISON`/`G1_HANGCHECK` and a
  real G1. The same rule is in the project board's README. Documentation only.
- [docs] zombieFredrik, Claude: **CLAUDE.md: the hard rules**, one line each with the section that holds the
  reason: r0; control-rate code only r2-r5; r3/r4 left exactly past a module's data, r2 the scratch register;
  a `lua` moves r3 at most 15 words; a module charged its dearest way (787 of 864 cycles a DSP); stalls
  declared, no margin; moves free in an instruction that computes; host commands waited on; the size the
  OS defines; knob laws on the 68k; a frame's subtype; the scales; measuring with the same bytes and the
  synth's own answer; the suite's flags; the Micro; R numbers and `real_g1` for real G1s. Checked: every
  rule against the NOTES section or CHANGELOG entry it names.
- [docs] zombieFredrik, Claude: **the real-G1 marks brought up to date.** Cartesian, Slope, PLL, Follow, DirtySpike,
  DirtySpkB and TZFM's Sync have played on Fredrik's Key with R21 (every module of R21, his word), so their
  `real_g1` notes go; Strike, new in R25 and played in G1-Emu only, gets one. Checked: check_web_bundle ALL OK.
- [tests] zombieFredrik, Claude: **a type the build lacks is refused, and the next patch taken**
  (`tests/check_unknown_type.py`). Reported: on the Micro (R25) a patch with Ctrl Send (122, not on the Micro) gave
  NME "code 5: Stream execute error" and every later upload seemed refused until a restart. Measured: NME's own bytes
  (G1-Emu's pcport-in.bin) replayed in g1patchtest get the same answer, `7E 05`, from Clavia's plain Micro OS and rack
  ROM and from ours, and the next patch an ACK with a pid on all of them; in NME the next patch fetched back from the
  synth is the one sent. "Every later upload" was NME's status line, which keeps the last error; "Clavia's OS takes
  it" was NME not sending that patch to a synth that says 3.03. No OS change: the fault is NME offering a Micro
  every 3.09 module. The check runs the Ctrl Send patch then a stock one on Clavia's Micro OS and rack ROM, our
  Micro image, a rack build without Ctrl Send (refused, then taken) and one with it (taken): all ok on R25.
- [micro, tests] zombieFredrik, Claude: **every module on the Micro but Note Out, Ctrl Send and KnobCV** ("micro":
  false gone from 43 module.json; KnobCV gets its micro_why: its poll chains on the OS main loop's first call, other
  code in the Micro's OS). `tests/check_micro.py` takes one prebuilt image (G1_MICRO_IMAGE, G1_RACK_IMAGE): the moved
  table, the three left out, the RAM after boot and after each demo patch, and every demo patch as on the rack (a
  patch whose 4 s differ is compared over 8 s by pitch at the best shift or, driven by noise, by loudness).
  `tests/check_micro_modules.py`: each module's own check in the Micro model against that one image, in parallel
  (G1_MICRO_JOBS), or on the rack (G1_MICRO_RACK); `tests/micro_bench.py` stands for the bench on the Micro (Out
  3/4 in a second run of the same patch). Checks: their bench may be named (G1_BENCH_BIN, G1_EMU_BUILD); wave,
  strikefold and reverb count one DSP on the Micro; flipflop's set case, circles' level, organ's click and reverb's
  Mix 0 no longer hang on one instant of a free-running thing; reverb's "no key" and strike's pair case take what
  the Micro gives, with the reasons (NOTES.md, "The modules' own checks on the Micro"). check_live_add.py and
  check_morph.py take the Micro (G1_MICRO_IMAGE). patch_rom.py: G1MODS_PREBUILT copies a built image instead of
  building; make_nme_data.py writes its files whole (parallel checks). Checked: all 51 module checks pass on the
  Micro model and on the rack (same bench), check_micro 64 demo patches, live adds of 16 modules and morphs on 45
  parameters on the Micro; rack builds byte for byte as before.

- [micro, build] zombieFredrik, Claude: **the Micro's OS packed, and room for every module.** A Micro build packs its
  OS as the rack's does (tools/packos.py, the same head, tail and unpacker: Clavia's 354,016 bytes -> 133,624) and
  stores the whole package after it in the flash (`MICRO_PKG_FLASH` $322000), copied at boot to `MICRO_RUN` $180000,
  data and all: nothing of ours is read from the Micro's flash after the boot (put_flash is put there), so its store's
  erases (not the rack's) need no change. The moved type table at $1E5000 as on the rack; $180000-$1E5000 is 413 KB.
  copy_routine's default destination is read when it is called (RUN depends on the target now). The knobs' LED bar
  while unpacking is the rack's only. Checked in the Micro model (hang-tools' bench, G1_REGPOISON=a5a5a5a5,
  G1_HANGCHECK=1): the packed plain Micro OS boots with its RAM image $100000-$1566E0 byte for byte the unpacked
  one's, 3.03 at its version address; the `all` build (frames included, next commit) boots with 3.09, 15 types and
  38 internal ones in the moved table; after boot and after a stock patch, frame8's both.pch, lucy.pch, speak.pch
  and cartesian.pch the RAM $17DD76-$180000, from the package's end to the table, and $1E8000-$1EFEE4 are untouched,
  the table unchanged since the boot, and the package byte for byte the flash's but in readx.s's cache (its answers
  kept). Plain Clavia Micro OS with a stock patch: $17DD76-$1EFEE4 untouched. Rack builds byte for byte as before.
- [micro, build] zombieFredrik, Claude: **the OS places the frames and the rest of the rack builds use, found in the
  Micro's OS.** `MICRO_ADDR_MORE` (g1rom.py): the escape frames' seven places, the morph laws ($115602, $1156B0,
  $11554C, the Mixer (3)'s +$10 and table), the master input ($124228), an audio type's LED ($116874), the allocator's
  two P checks (DSP libraries), the DSPs' host ports, a slot's base and section table (Lucy), the timer's tick read;
  `MICRO_RAM`: the slots ($175F40; the Micro has one, so the frames' scan stops at slot 0), the DSPs' count, the
  packets' change mask, the tick ($17DD70). osa() knows both; escape frames, DSP libraries, morph laws and the bounded
  X read (readx.s, its two constants relocated) are no longer refused on the Micro. `tools/micro_check.py` proves each:
  the same code at both places, every byte that differs an operand naming another place that lines up (16 bytes);
  each RAM variable by every use in the rack's OS whose place in the Micro is certain (79 of 79 for the slots, 31 of
  31 for the type table's base, none against). Note Out's, Ctrl Send's and KnobCV's main-loop hook, the rack's panel
  and the store's erases are not there (unchanged). Checked: micro_check exits 0; the twelve old types build and boot
  in the Micro model with 3.09 (hang-tools' bench, G1_REGPOISON, G1_HANGCHECK); the rack builds (all+panel on the ROM
  and on the 3.03b, all, HELLO+label) byte for byte as before. No real Micro.
- [micro, build] zombieFredrik, Claude: **G1MODS_HELLO=1 and G1MODS_LABEL on the Micro**, in its own way (its two
  7-segment digits, no LCD): `system/hello/micro.s` runs before the OS's "3.0" at start (the jsr at `$10142E`, the
  Micro's start routine `$1013F6`): HELLO sweeps one lit segment around both digits (two rounds, 50 ms a step), then
  " G1-Mods <label> " scrolls through them (250 ms a step), then Clavia's "3.0" with its blinking dot as before. The
  delay, the OS's call, its font (`$1572FA`, ASCII) and the display bytes (`$1572F4`) are read off the image and
  checked. The label at most 8 characters, as the rack's. Checked in g1boot's Micro model (hang-tools' bench,
  G1_REGPOISON=a5a5a5a5, G1_HANGCHECK=1): the digits sampled each million instructions read the sweep, G1, 1-, -M,
  Mo, od, ds, s , R, R2, 23, then 3.0; the routine draws 28 times (16 + 12); no hang; check_micro.py OK on the
  HELLO+R23 build (14 of 14 patches). The rack builds and the plain Micro build are byte for byte as before.
  NOTES.md "The Micro Modular". Not on a real Micro.
- [micro, tests] zombieFredrik, Claude: **check_micro.py said ok for nothing; now it checks.** Its bench
  (`../G1-Emu/build`) was older than G1-Emu's Micro model and booted the rack's own OS for both images (type table
  changed [], version WRONG, every patch "taken, plays"); on a bench with the model (hang-tools' build) the same
  `--micro all` image gives the twelve types and 3.09. The check now boots Clavia's plain Micro OS first and stops
  when the bench has no Micro model (`G1_EMU_BUILD` picks one); writes the patches with our module descriptions
  (`G1_MODULES_XML`, without them our modules' parameters were left out: mux8.pch silent on the rack too); counts a
  patch as taken only if the OS confirms it and its IAm says 3.09 on the Micro; sends the note through the MIDI port
  (the Micro's OS, Clavia's too, ignores NME's keyboard message: an OscA stays at E4); and compares each patch with
  the rack build of the same tree, the Micro's Out 1 against the rack's 1 and 3, Out 2 against 2 and 4. Only module
  folders with micro true play; frame variants have no type. `tools/micro_check.py --more` reads off the rack-only
  OS addresses in the Micro (the escape frames' are there). Checked: 14 of 14 patches ok on hang-tools' bench
  (G1_REGPOISON=a5a5a5a5); on the old bench the check stops with FAILED. NOTES.md "The Micro Modular". No real Micro.
- [site] zombieFredrik, Claude: the footer says product names are trademarks of their owners, used only to say what a module is modelled after (Based on); no affiliation or endorsement.
- [strike, strikefold] zombieFredrik, Claude: **a strike rises in 2 ms instead of one sample**, a vactrol's attack:
  Fredrik's patch with Lucy's gates into two Strikes (Env into Fold's CV and Symm CV) clicked on every strike, the
  VCA and Env stepping from 0 to the top in one sample (15 one-sample jumps above 25 % of the peak in 5 s). The
  envelope now rises linearly by r a sample from where it is (so a strike on a strike does not jump) to 1, 0 to 1 in
  2 ms, and falls from there as before (Decay's law, Decay CV, the top unchanged). One state does both, its sign the
  phase (above 0 the attack, -1 at the top, below 0 the fall, 0 at rest), chosen by `ifgt.u` / `ifes` / `iflt`, no
  branch. Linear and not exponential: for a given rise it has the gentlest start, and the VCA, in t's first 0.3, opens
  over 0.6 ms of it. **Strike 33 -> 39 cycles on the chip, no stall; StrikeFold 71 -> 76 plain, 86 -> 90 with stalls.**
  The time is `ATTACK_MS` in each build.py (G1MODS_STRIKE_ATTACK_MS builds another to measure): 1 ms left onset
  corners of 5 % of the peak in the second difference, 2 ms 2-4 %, 3 ms 2 %; the strike's first 20 ms within 0.6 dB
  of the instant strike's at 2 ms (0.3 at 1 ms, 0.8 at 3 ms), the peak the same. Checked on the stall-counting bench,
  all+panel on the 3.03b: the click patch 15 jumps -> 0; StrikeFold's demo a 100 % step at the strike -> none, its
  first 0.5 ms 0.998 -> 0.012 of the peak a sample; check_strike (the model now has the attack: t sample for sample;
  new: the attack's length 190 samples as the model's, t's 10-90 % 1.6 ms, the VCA open after 0.58 ms, Env's top the
  model's 1; the strike's Env tolerance 64 -> 72 bench words: on next it was already 63.98, the bench's own droop over
  the 0.4 s fall); check_strikefold (new: Attack; G1_BENCH_BIN and G1MODS_NOBUILD as check_strike's), check_leds
  (strike, strikefold, lpg), check_panel_lights, check_web_bundle, check_nme_data against the NME layer written from
  this tree, check_morph (G1MODS_MORPH_ALL, the patches with Strike and StrikeFold, rack and 3.03b: 0 words differ),
  check_live_add (patches 3 and 10: 0 words differ), check_panel_frames ok; strike.pch, strike-fold.pch,
  strikefold.pch and the click patch with 120 knob moves each on the 3.03b as `os =`, poison a5a5a5a5 and 0: no
  HANG, all sound. Not played on a real G1.
- [Lucy] zombieFredrik, Claude: the panel's Wave buttons got Rate's new names by mistake in the previous entry (a replace that did not stay inside Rate's button); Wave's Gate .. Gld are back, and Rate's first eight read /64 .. /6 as meant.
- [Modules, NME, site] zombieFredrik, Claude: **`based_on` in every module.json**: one line, plain words, what the module comes from (an instrument, a paper, another module), taken from its own text (`""` where it names nothing: Divider, FlipFlop, PLL, TZFM, the frames); Lucy's line ("ALM Pamela's Workout and clock modules like it") is from Fredrik's brief in the work repo's docs/total-proposal.md, not from its module.json. `credits` stays the longer note. `tools/make_nme_data.py` writes `author` and `based_on` into each module's NME entry (`<attribute name="author" type="string" ...>`, `based_on` left out when empty), which NME's Inspector shows as By and Based on (NME branch `credits`); the site's data sheet shows Based on under Author (`web/make_bundle.py`, `web/app.js`, Spanish "Basado en"). Checked: check_nme_data against the NME layer written by --layer (ok), check_web_bundle (ALL OK), make_bundle (56 modules, based_on in the bundle).
- [Lucy] zombieFredrik, Claude: **Rate counts against sixteenths**: x1 is a step a sixteenth, as a step sequencer counts, and the default (was a step a beat, so /2 was a step every two beats); the same twenty rates, named four times lower (/64 .. x12), so saved patches play as before and only the knob's names move. Checked: check_lucy, panel lights.
- [strike] zombieFredrik, Claude: **Strike (frame8's variant 45), a VCA struck by a trigger with an Env output for a
  shaper's CV** (Fredrik's design: on the DPO Strike is not part of the folder; StrikeFold's law as a module of its own,
  so a strike can drive Fold, DirtySpike, TZFM's Index or anything else). In, Trig, CV, Decay CV; Out, Env; Decay,
  Level, CV amt, Decay amt; the Trig LED. t = Level + CV amt * CV * 4 + the envelope (StrikeFold's t, Level in Fold's
  place); Out = In * min(t / 0.3, 1), StrikeFold's VCA; Env = (t - 0.3) * 32 / (127 * 0.7), so Fold's CV at CV amt
  127 (127/128) and Fold 0 drives In by StrikeFold's 1 + 15 f. Decay CV (new): the loss scaled by 1 - 4 Decay amt *
  CV, from Decay's second word 4L (a full unipolar CV holds a strike). **33 cycles on the chip, no stall** (the
  glide by `mac -s,#$9`, two chains side by side). **Strike -> Fold against StrikeFold** (check_strike.py, one OscA
  and one gate into both): below StrikeFold's hold (In at 0.177) the same words before the strike and in the VCA
  range, -40 dB for the first 2 ms of a strike (Fold's f stops at 127/128 while t is within 0.55 % of 1), -57 dB to
  20 ms (the DC blocker), -84 dB after (f's last bits); **with an oscillator at full level they part** where
  StrikeFold holds the driven wave at 3 and Fold folds on: up to the whole peak for ~0.1 s at Decay 96 (0-20 ms 12 dB
  quieter and 0.39x as bright, 20-60 ms 1.6x as bright). That is audible, so StrikeFold and the folders' library stay
  and Strike stands beside them (NOTES.md, "Strike"). Overlap with the LPG: both strike a VCA; the LPG is a vactrol
  with a filter and Ping, Strike a plain exponential VCA whose point is Env. Checked: check_strike.py all ok (the
  laws against strike.asm's arithmetic in integers within 64 of the bench's words, the strike sample for sample for
  105,000 samples, Decay CV times within 5 samples of the model's, the glide, knobs moving); check_leds (strike,
  strikefold, lpg), check_panel_lights, check_panel_frames, check_web_bundle, check_nme_data against the NME layer,
  check_morph (G1MODS_MORPH_ALL, the patch with Strike, rack and 3.03b) and check_live_add (patch 10, 0 words
  differ) ok; check_strikefold and check_fold unchanged; strike.pch and strike-fold.pch with 60 and 120 knob moves
  on the 3.03b as `os =`, poison a5a5a5a5 and 0: no HANG. Not played on a real G1.
- [Tests] zombieFredrik, Claude: **check_dirtyspike's first-DirtySpike case looks 600 samples each way for the lag** (was 64): with the other modules' code reordered the two ROMs start the demo further apart, and its LFO needs the one lag that fits both oscillators (the demo read 74,584 samples different on the merged tree, 0 with the wider search; the six Shape runs were 0 both times).
- [tests] zombieFredrik, Claude: **the 5-Step Seq's and the FlipFlop's checks and `tests/check_leds.py` read whole
  light and meter messages only**, as `check_cartesian.py` does since the entry below (a message the OS broke off
  for another gave the Cartesian's check a cell of 240; these three read the same way and had not failed). Two of
  them are Animatek's modules' checks: a commit of its own, to take or leave. Checked: `check_step_seq_5.py`,
  `check_flipflop.py`, `tests/check_leds.py` (15 modules): OK.
- [tests] zombieFredrik, Claude: **`check_cartesian.py`'s "the meter carried cells [0 ... 15, 240]" was the check,
  not the Cartesian**: the OS breaks a meter message off to send another first (its answer to a patch packet) and
  sends it again whole, and the check read the byte after `3a 00`, the other message's $F0, as the cell (the PC
  Port's log: `f0 33 50 06 01 3a 00 | f0 33 58 06 01 7f 01 f7 | f0 33 50 06 01 3a 00 01 ...`; the value routine
  cannot answer more than 16). It reads whole messages now, as six of the nine such checks did; so do the 5-Step
  Seq's and the FlipFlop's checks and `tests/check_leds.py` (the same reading, not failed yet). No module's code
  changes: the ROM is the one of before. Asked with it, and audited: `tools/dspsame.py` now compares every value a
  memory word held on the way and their order, not only the last, so a word the 68k reads at a moment of its own (a
  light, a meter, a poll) can hold nothing in a reordered source that it did not hold before: the 35 reordered
  sources against their sources before are the same on every way through by that too; the 24 types with an `led`,
  `steps` or `bits` word write it as often a pass as before. Checked: `check_cartesian.py`, `tests/check_leds.py`,
  `check_step_seq_5.py`, `check_flipflop.py` (below). NOTES.md, "A word the 68k reads".
- [rotary] zombieFredrik, Claude: **the Rotary's lines back in X: an Organ, the Rotary and the Reverb load again**
  (`check_reverb.py`'s last case granted 0 voices on `next`). The cause was Y, and Y alone: the common area has
  to fit one DSP, the Reverb's lines are 1,295 of a DSP's 1,472 Y words, and the Rotary's 260 beside them made 1,558
  (X 951, cycles 317 of 787, P 640: nothing else near). Now the two lines are in X behind the words with names (308
  X words, it was 297 before the rewrite) and Y keeps four (where the lines are written, the three delays): the
  common area is X 1,207, Y 1,302, and with the two voices the OS puts beside it X 1,375, Y 1,314 (before the
  rewrite: X 1,364, Y 1,310). The code is the same but for the lines' space and their place, found from r3 with
  one more addition whose sum also gives the X words' end (the `lua` is gone): **106 cycles** on the dearest way
  (107), none of them a stall, 206 words of code. `nme-modules.xml`: x-mem 20.9, y-mem 0.3. NOTES.md, "The Rotary
  at half its cycles", "The lines back in X". Checked: the DSP code alone on G1-Emu's DSP core against the Rotary
  of before the rewrite, 4.5 million samples with 6,700 knob steps: every output word the same (and against
  `next`'s); `check_reverb.py` every case ok, the last with 8 voices granted; `check_rotary.py`, `check_organ.py`,
  `check_morph.py` (every parameter of its patch, rack and 3.03b), `check_live_add.py` for its patch,
  `check_panel_frames.py`, `check_panel_lights.py`, `check_web_bundle.py`, `check_nme_data.py` against the layer
  written from this tree: ok. In the bench against the build with the lines in Y: the demo the same words from the first sample (rack ROM
  and 3.03b), 17 of the check's 19 cases the same from the first sample (12.6 million words), the two others (the
  drum's Speed step at 1 s) the same to the end with the step at a moment when its words reach the DSP at the
  same time in both builds (at 1 s they are 67 microseconds apart). In the bench that counts stalls
  (`ext/build-stalls`), 3.03b with every module and the panel: the eight-voice patch of the Reverb's check gets
  its 8 voices, six on DSP 0 (795 of 864 cycles) and the common area with two on DSP 1 (563; 684 before the
  rewrite); `organ-rotary-session.pch` five voices and the Rotary on DSP 0 at 744, six voices at 719 with the
  Rotary on DSP 1 at 197; no sample clock missed in any, nor with knobs moving and the registers poisoned
  `a5a5a5a5` or 0 under G1_HANGCHECK. Not on a real G1.
- [modules] zombieFredrik, Claude: **the stalls won back where another order computes the same: 35 modules, the
  entries below, a commit each.** Over all 53 modules the cycles on the chip go from 6,924 to 6,491 (5,940 to 5,781 as
  G1-Emu counts: a line of moves alone that rode on a neighbour is a cycle less there too); what the OS is told and
  NME's load figures follow. Nothing a module computes changed. Checked on the build with all of them: every module's
  own check (35, each ok); `check_morph.py` with every parameter (51 modules, 369 parameters, the rack ROM and the
  3.03b: OK); `check_live_add.py` (every module added live against uploaded whole, both targets: 0 words differ in
  every patch); `check_nme_data.py` against the layer, `check_web_bundle.py`, `check_panel_lights.py`,
  `check_panel_frames.py`: ok; `tests/same_words.py` on 78 patches and the knobs moved on the 3.03b on as many (each
  module's entry); G1-Emu's profile on three of them reordered (DirtySpike 159.0 cycles a sample and 29 stalls, the
  TZFM 43.0 and 9: the count to the cycle; OP4's mean 128.5 -> 120.0). The Organ with a Rotary: five voices on DSP 0
  and the Rotary on DSP 1, six the same, as before the reordering. Not reordered: Fold (its library is one chain: 8
  stalls in 23 cycles, nothing to put between), the three frames, Animatek's fourteen (a proposal of its own) and the
  Rotary (rewritten on a branch of its own). NOTES.md, "Pipeline stalls", has what is left and why, and the table.
- [slope] zombieFredrik, Claude: **Slope: 83 -> 77 cycles on the chip's dearest way (69 -> 68 as G1-Emu counts), the
  same words out.** `tools/dspspace.py`: 5 changes (a reading move a line or two later, lines changing place, a line
  of moves alone riding on a neighbour). NME's load 2.7 -> 2.5. Checked: `dspsame.py` against the source before (the
  same on every way through); `tests/same_words.py`, the build before against this one: the same words on slope.pch;
  `check_slope.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the levels
  the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the entry that
  closes these, above).
- [lucy] zombieFredrik, Claude: **Lucy: 101 -> 97 cycles on the chip's dearest way (88 -> 86 as G1-Emu counts), the
  same words out.** `tools/dspspace.py` --distances-elsewhere: 41 changes (a reading move a line or two later, lines
  changing place, a line of moves alone riding on a neighbour). NME's load 3.2 -> 3.1. Checked: `dspsame.py` against
  the source before (the same on every way through); `tests/same_words.py`, the build before against this one: the
  same words on lucy.pch; the same words with no note on lucy-chaos.pch (it follows the note, which lands a sample
  apart on two builds); lucy-talks.pch with the knobs moved: +1.1 dB, its dice falling otherwise when a knob lands a
  sample apart; `check_lucy.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG,
  the levels the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the
  entry that closes these, above).
- [lorenz] zombieFredrik, Claude: **Lorenz: 96 -> 80 cycles on the chip's dearest way (78 -> 74 as G1-Emu counts), the
  same words out.** `tools/dspspace.py`: 11 changes (a reading move a line or two later, lines changing place, a line
  of moves alone riding on a neighbour). NME's load 12.3 -> 10.2. Checked: `dspsame.py` against the source before (the
  same on every way through); `tests/same_words.py`, the build before against this one: the same words on lorenz.pch;
  `check_lorenz.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the levels
  the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the entry that
  closes these, above).
- [knobcv] zombieFredrik, Claude: **KnobCV: 38 -> 36 cycles on the chip's dearest way (32 -> 31 as G1-Emu counts), the
  same words out.** `tools/dspspace.py`: 2 changes (a reading move a line or two later, lines changing place, a line
  of moves alone riding on a neighbour). NME's load 1.2 -> 1.2. Checked: `dspsame.py` against the source before (the
  same on every way through); `tests/same_words.py`, the build before against this one: the same words on knobcv.pch;
  the same words with no note on lucy-talks.pch (it follows the note, which lands a sample apart on two builds); lucy-
  talks.pch with the knobs of its eight modules moved: +1.1 dB (Lucy's dice fall otherwise when a knob lands a sample
  apart); `check_knobcv.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the
  levels the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the entry
  that closes these, above).
- [snare9] zombieFredrik, Claude: **Snare9: 135 -> 124 cycles on the chip's dearest way (115 -> 109 as G1-Emu counts),
  the same words out.** `tools/dspspace.py`: 61 changes (a reading move a line or two later, lines changing place, a
  line of moves alone riding on a neighbour). NME's load 17.3 -> 15.9. Checked: `dspsame.py` against the source before
  (the same on every way through); `tests/same_words.py`, the build before against this one: the same words on
  snare9.pch; `check_snare9.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG,
  the levels the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the
  entry that closes these, above).
- [snare8] zombieFredrik, Claude: **Snare8: 130 -> 122 cycles on the chip's dearest way (112 -> 110 as G1-Emu counts),
  the same words out.** `tools/dspspace.py`: 53 changes (a reading move a line or two later, lines changing place, a
  line of moves alone riding on a neighbour). NME's load 16.6 -> 15.6. Checked: `dspsame.py` against the source before
  (the same on every way through); `tests/same_words.py`, the build before against this one: the same words on
  snare8.pch; `check_snare8.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG,
  the levels the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the
  entry that closes these, above).
- [kick9] zombieFredrik, Claude: **Kick9: 123 -> 113 cycles on the chip's dearest way (103 -> 99 as G1-Emu counts),
  the same words out.** `tools/dspspace.py`: 43 changes (a reading move a line or two later, lines changing place, a
  line of moves alone riding on a neighbour). NME's load 15.7 -> 14.5. Checked: `dspsame.py` against the source before
  (the same on every way through); `tests/same_words.py`, the build before against this one: the same words on
  kick9.pch; `check_kick9.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG,
  the levels the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the
  entry that closes these, above).
- [kick8] zombieFredrik, Claude: **Kick8: 131 -> 121 cycles on the chip's dearest way (110 -> 105 as G1-Emu counts),
  the same words out.** `tools/dspspace.py`: 31 changes (a reading move a line or two later, lines changing place, a
  line of moves alone riding on a neighbour). NME's load 16.8 -> 15.5. Checked: `dspsame.py` against the source before
  (the same on every way through); `tests/same_words.py`, the build before against this one: the same words on
  kick8.pch; `check_kick8.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG,
  the levels the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the
  entry that closes these, above).
- [hat9] zombieFredrik, Claude: **Hat9: 110 -> 103 cycles on the chip's dearest way (97 -> 95 as G1-Emu counts), the
  same words out.** `tools/dspspace.py`: 22 changes (a reading move a line or two later, lines changing place, a line
  of moves alone riding on a neighbour). NME's load 14.1 -> 13.2. Checked: `dspsame.py` against the source before (the
  same on every way through); `tests/same_words.py`, the build before against this one: the same words on hat9.pch;
  `check_hat9.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the levels
  the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the entry that
  closes these, above).
- [hat8] zombieFredrik, Claude: **Hat8: 98 -> 91 cycles on the chip's dearest way (87 -> 84 as G1-Emu counts), the
  same words out.** `tools/dspspace.py`: 26 changes (a reading move a line or two later, lines changing place, a line
  of moves alone riding on a neighbour). NME's load 12.5 -> 11.6. Checked: `dspsame.py` against the source before (the
  same on every way through); `tests/same_words.py`, the build before against this one: the same words on hat8.pch;
  `check_hat8.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the levels
  the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the entry that
  closes these, above).
- [divider] zombieFredrik, Claude: **Divider: 287 -> 266 cycles on the chip's dearest way (263 -> 256 as G1-Emu
  counts), the same words out.** `tools/dspspace.py`: 69 changes (a reading move a line or two later, lines changing
  place, a line of moves alone riding on a neighbour). NME's load 9.2 -> 8.5. Checked: `dspsame.py` against the source
  before (the same on every way through); `tests/same_words.py`, the build before against this one: the same words on
  divider.pch; `check_divider.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no
  HANG, the levels the build before's; check_morph (every parameter) and check_live_add on the build with all of them
  (the entry that closes these, above).
- [chiparp] zombieFredrik, Claude: **ChipArp: 244 -> 234 cycles on the chip's dearest way (231 -> 229 as G1-Emu
  counts), the same words out.** `tools/dspspace.py`: 10 changes (a reading move a line or two later, lines changing
  place, a line of moves alone riding on a neighbour). NME's load 7.8 -> 7.5. Checked: `dspsame.py` against the source
  before (the same on every way through); `tests/same_words.py`, the build before against this one: the same words on
  chiparp.pch; `check_chiparp.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no
  HANG, the levels the build before's; check_morph (every parameter) and check_live_add on the build with all of them
  (the entry that closes these, above).
- [byte] zombieFredrik, Claude: **Byte: 177 -> 164 cycles on the chip's dearest way (162 -> 157 as G1-Emu counts), the
  same words out.** `tools/dspspace.py`: 21 changes (a reading move a line or two later, lines changing place, a line
  of moves alone riding on a neighbour). NME's load 22.6 -> 21.0. Checked: `dspsame.py` against the source before (the
  same on every way through); `tests/same_words.py`, the build before against this one: the same words on byte.pch;
  `check_byte.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the levels
  the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the entry that
  closes these, above).
- [chip] zombieFredrik, Claude: **Chip: 127 -> 113 cycles on the chip's dearest way (104 -> 98 as G1-Emu counts), the
  same words out.** The turn's word goes straight into r1 (`move x:(r3),r1` for `move x:(r3),a` / `move a1,r1`);
  `tools/dspspace.py` --distances-elsewhere: 25 changes (a reading move a line or two later, lines changing place, a
  line of moves alone riding on a neighbour). NME's load 16.2 -> 14.5. Checked: `dspsame.py` against the source before
  (the same on every way through); `tests/same_words.py`, the build before against this one: the same words on
  chip.pch; `check_chip.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the
  levels the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the entry
  that closes these, above).
- [acid] zombieFredrik, Claude: **Acid: 180 -> 168 cycles on the chip's dearest way (153 -> 148 as G1-Emu counts), the
  same words out.** `tools/dspspace.py`: 17 changes (a reading move a line or two later, lines changing place, a line
  of moves alone riding on a neighbour). NME's load 23.0 -> 21.5. Checked: `dspsame.py` against the source before (the
  same on every way through); `tests/same_words.py`, the build before against this one: the same words with no note on
  acid.pch (it follows the note, which lands a sample apart on two builds); `check_acid.py`: ok; its knobs moved on
  the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the levels the build before's; check_morph (every
  parameter) and check_live_add on the build with all of them (the entry that closes these, above).
- [csaw] zombieFredrik, Claude: **CSaw: 162 -> 151 cycles on the chip's dearest way (132 -> 130 as G1-Emu counts), the
  same words out.** The turn's word goes straight into r1 (`move x:(r3),r1` for `move x:(r3),a` / `move a1,r1`);
  `tools/dspspace.py` --distances-elsewhere: 18 changes (a reading move a line or two later, lines changing place, a
  line of moves alone riding on a neighbour). NME's load 20.7 -> 19.3. Checked: `dspsame.py` against the source before
  (the same on every way through); `tests/same_words.py`, the build before against this one: the same words on
  csaw.pch; `check_csaw.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the
  levels the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the entry
  that closes these, above).
- [circles] zombieFredrik, Claude: **Circles: 231 -> 213 cycles on the chip's dearest way (191 -> 184 as G1-Emu
  counts), the same words out.** The turn's word goes straight into r1 (`move x:(r3),r1` for `move x:(r3),a` / `move
  a1,r1`); `tools/dspspace.py` --distances-elsewhere: 34 changes (a reading move a line or two later, lines changing
  place, a line of moves alone riding on a neighbour). NME's load 29.5 -> 27.2. Checked: `dspsame.py` against the
  source before (the same on every way through); `tests/same_words.py`, the build before against this one: the same
  words on circles.pch, drive.pch; with its knobs moved (levels 0.7 and 0.8 dB apart over the 4 s) circles.pch is the
  same words again from 1.95 s on, and drive.pch stays a knob's sample apart to the end, its level within 0.0004 dB;
  `check_circles.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the levels
  the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the entry that
  closes these, above).
- [cz] zombieFredrik, Claude: **CZ: 172 -> 157 cycles on the chip's dearest way (143 -> 137 as G1-Emu counts), the
  same words out.** The turn's word goes straight into r1 (`move x:(r3),r1` for `move x:(r3),a` / `move a1,r1`);
  `tools/dspspace.py` --distances-elsewhere: 27 changes (a reading move a line or two later, lines changing place, a
  line of moves alone riding on a neighbour). NME's load 22.0 -> 20.1. Checked: `dspsame.py` against the source before
  (the same on every way through); `tests/same_words.py`, the build before against this one: the same words on cz.pch;
  `check_cz.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the levels the
  build before's; check_morph (every parameter) and check_live_add on the build with all of them (the entry that
  closes these, above).
- [swarm] zombieFredrik, Claude: **Swarm: 162 -> 143 cycles on the chip's dearest way (135 -> 127 as G1-Emu counts),
  the same words out.** The turn's word goes straight into r1 (`move x:(r3),r1` for `move x:(r3),a` / `move a1,r1`);
  `tools/dspspace.py` --distances-elsewhere: 21 changes (a reading move a line or two later, lines changing place, a
  line of moves alone riding on a neighbour). NME's load 20.7 -> 18.3. Checked: `dspsame.py` against the source before
  (the same on every way through); `tests/same_words.py`, the build before against this one: the same words on
  swarm.pch; `check_swarm.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG,
  the levels the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the
  entry that closes these, above).
- [monk] zombieFredrik, Claude: **Monk: 152 -> 135 cycles on the chip's dearest way (134 -> 125 as G1-Emu counts), the
  same words out.** The distances to its turns' code, numbers in the source until now, are written as labels
  (`#(there-here)`, the same words); `tools/dspspace.py`: 45 changes (a reading move a line or two later, lines
  changing place, a line of moves alone riding on a neighbour). NME's load 19.4 -> 17.3. Checked: `dspsame.py` against
  the source before (the same on every way through); `tests/same_words.py`, the build before against this one: the
  same words on monk.pch; `check_monk.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and
  0): no HANG, the levels the build before's; check_morph (every parameter) and check_live_add on the build with all
  of them (the entry that closes these, above).
- [wave] zombieFredrik, Claude: **Wave: 182 -> 155 cycles on the chip's dearest way (154 -> 145 as G1-Emu counts), the
  same words out.** `tools/dspspace.py`: 23 changes (a reading move a line or two later, lines changing place, a line
  of moves alone riding on a neighbour). NME's load 23.3 -> 19.8. Checked: `dspsame.py` against the source before (the
  same on every way through); `tests/same_words.py`, the build before against this one: the same words on wave.pch;
  `check_wave.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the levels
  the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the entry that
  closes these, above).
- [trio] zombieFredrik, Claude: **Trio: 186 -> 167 cycles on the chip's dearest way (155 -> 144 as G1-Emu counts), the
  same words out.** `tools/dspspace.py` --distances-elsewhere: 31 changes (a reading move a line or two later, lines
  changing place, a line of moves alone riding on a neighbour). NME's load 23.8 -> 21.4. Checked: `dspsame.py` against
  the source before (the same on every way through); `tests/same_words.py`, the build before against this one: the
  same words on trio.pch; `check_trio.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and
  0): no HANG, the levels the build before's; check_morph (every parameter) and check_live_add on the build with all
  of them (the entry that closes these, above).
- [source] zombieFredrik, Claude: **Source: 393 -> 353 cycles on the chip's dearest way (349 -> 339 as G1-Emu counts),
  the same words out.** `tools/dspspace.py`: 32 changes (a reading move a line or two later, lines changing place, a
  line of moves alone riding on a neighbour). NME's load 12.6 -> 11.3. Checked: `dspsame.py` against the source before
  (the same on every way through); `tests/same_words.py`, the build before against this one: the same words on
  source.pch; `check_source.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG,
  the levels the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the
  entry that closes these, above).
- [reverb] zombieFredrik, Claude: **Reverb: 190 -> 170 cycles on the chip's dearest way (161 -> 155 as G1-Emu counts),
  the same words out.** The distances to its turns' code, numbers in the source until now, are written as labels
  (`#(there-here)`, the same words); `tools/dspspace.py`: 57 changes (a reading move a line or two later, lines
  changing place, a line of moves alone riding on a neighbour). NME's load 24.3 -> 21.7. Checked: `dspsame.py` against
  the source before (the same on every way through); `tests/same_words.py`, the build before against this one: the
  same words on reverb.pch; `check_reverb.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5
  and 0): no HANG, the levels the build before's; check_morph (every parameter) and check_live_add on the build with
  all of them (the entry that closes these, above).
- [follow] zombieFredrik, Claude: **Follow: 66 -> 58 cycles on the chip's dearest way (53 -> 50 as G1-Emu counts), the
  same words out.** `tools/dspspace.py`: 12 changes (a reading move a line or two later, lines changing place, a line
  of moves alone riding on a neighbour). NME's load 2.1 -> 1.9. Checked: `dspsame.py` against the source before (the
  same on every way through); `tests/same_words.py`, the build before against this one: the same words with no note on
  follow.pch (it follows the note, which lands a sample apart on two builds); `check_follow.py`: ok; its knobs moved
  on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the levels the build before's; check_morph (every
  parameter) and check_live_add on the build with all of them (the entry that closes these, above).
- [speak] zombieFredrik, Claude: **Speak: 168 -> 163 cycles on the chip's dearest way (142 -> 141 as G1-Emu counts),
  the same words out.** `tools/dspspace.py` --distances-elsewhere: 42 changes (a reading move a line or two later,
  lines changing place, a line of moves alone riding on a neighbour). NME's load 21.5 -> 20.8. Checked: `dspsame.py`
  against the source before (the same on every way through); `tests/same_words.py`, the build before against this one:
  the same words on speak.pch; `check_speak.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5
  and 0): no HANG, the levels the build before's; check_morph (every parameter) and check_live_add on the build with
  all of them (the entry that closes these, above).
- [triple] zombieFredrik, Claude: **Triple: 215 -> 193 cycles on the chip's dearest way (175 -> 162 as G1-Emu counts),
  the same words out.** The turn's word goes straight into r1 (`move x:(r3),r1` for `move x:(r3),a` / `move a1,r1`);
  `tools/dspspace.py` --distances-elsewhere: 88 changes (a reading move a line or two later, lines changing place, a
  line of moves alone riding on a neighbour). NME's load 27.5 -> 24.7. Checked: `dspsame.py` against the source before
  (the same on every way through); `tests/same_words.py`, the build before against this one: the same words with no
  note on triple.pch (it follows the note, which lands a sample apart on two builds); `check_triple.py`: ok; its knobs
  moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the levels the build before's; check_morph
  (every parameter) and check_live_add on the build with all of them (the entry that closes these, above).
- [organ] zombieFredrik, Claude: **Organ: 101 -> 99 cycles on the chip's dearest way (81 -> 79 as G1-Emu counts), the
  same words out.** The distances to its turns' code, numbers in the source until now, are written as labels
  (`#(there-here)`, the same words); `tools/dspspace.py`: 18 changes (a reading move a line or two later, lines
  changing place, a line of moves alone riding on a neighbour). NME's load 12.9 -> 12.7. Checked: `dspsame.py` against
  the source before (the same on every way through); `tests/same_words.py`, the build before against this one: the
  same words on organ.pch; `check_organ.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and
  0): no HANG, the levels the build before's; check_morph (every parameter) and check_live_add on the build with all
  of them (the entry that closes these, above).
- [op4] zombieFredrik, Claude: **Op4: 167 -> 151 cycles on the chip's dearest way (133 -> 125 as G1-Emu counts), the
  same words out.** The distances to its turns' code, numbers in the source until now, are written as labels
  (`#(there-here)`, the same words); `tools/dspspace.py`: 48 changes (a reading move a line or two later, lines
  changing place, a line of moves alone riding on a neighbour). NME's load 21.4 -> 19.3. Checked: `dspsame.py` against
  the source before (the same on every way through); `tests/same_words.py`, the build before against this one: the
  same words on op4-bass.pch, op4-bell.pch, op4-brass.pch, op4-drawbars.pch, op4.pch; `check_op4.py`: ok; its knobs
  moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the levels the build before's; check_morph
  (every parameter) and check_live_add on the build with all of them (the entry that closes these, above).
- [cartesian] zombieFredrik, Claude: **Cartesian: 183 -> 170 cycles on the chip's dearest way (161 -> 157 as G1-Emu
  counts), the same words out.** `tools/dspspace.py`: 15 changes (a reading move a line or two later, lines changing
  place, a line of moves alone riding on a neighbour). NME's load 5.9 -> 5.4. Checked: `dspsame.py` against the source
  before (the same on every way through); `tests/same_words.py`, the build before against this one: the same words
  with no note on cartesian.pch (it follows the note, which lands a sample apart on two builds); complex-v2: as the
  TZFM's entry says; `check_cartesian.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and
  0): no HANG, the levels the build before's; check_morph (every parameter) and check_live_add on the build with all
  of them (the entry that closes these, above).
- [lpg] zombieFredrik, Claude: **LPG: 109 -> 99 cycles on the chip's dearest way (83 -> 80 as G1-Emu counts), the same
  words out.** `tools/dspspace.py` --distances-elsewhere: 18 changes (a reading move a line or two later, lines
  changing place, a line of moves alone riding on a neighbour). NME's load 13.9 -> 12.7. Checked: `dspsame.py` against
  the source before (the same on every way through); `tests/same_words.py`, the build before against this one: lpg.pch
  sounds only with its note: the levels +1.0014 dB, +1.0014 dB; lpg.pch with its Level opened by a knob and no note:
  the same words from 0.27 s on (262,126 words), and with four knobs set from 0.46 s (with a note its ping meets a
  free oscillator where the note finds it: the build before alone gives an rms of 7.2 to 10.8 by when the note comes);
  `check_lpg.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the levels the
  build before's; check_morph (every parameter) and check_live_add on the build with all of them (the entry that
  closes these, above).
- [pll] zombieFredrik, Claude: **PLL: 62 -> 60 cycles on the chip's dearest way (50 -> 50 as G1-Emu counts), the same
  words out.** `tools/dspspace.py`: 2 changes (a reading move a line or two later, lines changing place, a line of
  moves alone riding on a neighbour). NME's load 7.9 -> 7.7. Checked: `dspsame.py` against the source before (the same
  on every way through); `tests/same_words.py`, the build before against this one: the same words on pll.pch;
  `check_pll.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the levels the
  build before's; check_morph (every parameter) and check_live_add on the build with all of them (the entry that
  closes these, above).
- [tzfm] zombieFredrik, Claude: **TZFM: 56 -> 52 cycles on the chip's dearest way (44 -> 43 as G1-Emu counts), the
  same words out.** `tools/dspspace.py`: 3 changes (a reading move a line or two later, lines changing place, a line
  of moves alone riding on a neighbour). NME's load 7.2 -> 6.6. Checked: `dspsame.py` against the source before (the
  same on every way through); `tests/same_words.py`, the build before against this one: the same words on tzfm.pch;
  complex-v2 (a ClkGen and a Cartesian in it) is other words on this build, and the same words on a build with only
  the TZFM reordered as on one with only the Cartesian: the patch's start against Clavia's clock, not the module
  (NOTES.md); `check_tzfm.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG,
  the levels the build before's; check_morph (every parameter) and check_live_add on the build with all of them (the
  entry that closes these, above).
- [strikefold] zombieFredrik, Claude: **StrikeFold: 88 -> 86 cycles on the chip's dearest way (71 -> 71 as G1-Emu
  counts), the same words out.** `tools/dspspace.py`: 2 changes (a reading move a line or two later, lines changing
  place, a line of moves alone riding on a neighbour). NME's load 11.3 -> 11.0. Checked: `dspsame.py` against the
  source before (the same on every way through); `tests/same_words.py`, the build before against this one: the same
  words on strikefold.pch; `check_strikefold.py`: ok; its knobs moved on the 3.03b (`os =`, HANGCHECK, poison a5a5a5a5
  and 0): no HANG, the levels the build before's; check_morph (every parameter) and check_live_add on the build with
  all of them (the entry that closes these, above).
- [dirtyspike] zombieFredrik, Claude: **DirtySpike: 200 -> 188 cycles on the chip's dearest way (160 -> 159 as G1-Emu
  counts), the same words out.** `tools/dspspace.py`: 12 changes (a reading move a line or two later, lines changing
  place, a line of moves alone riding on a neighbour). NME's load 25.6 -> 24.0. Checked: `dspsame.py` against the
  source before (the same on every way through); `tests/same_words.py`, the build before against this one: the same
  words on dirtyspike-strikefold.pch; the same words with no note on dirtyspike-angle.pch, dirtyspike.pch (it follows
  the note, which lands a sample apart on two builds); `check_dirtyspike.py`: ok; its knobs moved on the 3.03b (`os
  =`, HANGCHECK, poison a5a5a5a5 and 0): no HANG, the levels the build before's; check_morph (every parameter) and
  check_live_add on the build with all of them (the entry that closes these, above).
- [rotary] zombieFredrik, Claude: **the Rotary at half its cycles, the same words out**: 209 cycles on its dearest
  way with the DSP56300's pipeline stalls (161 as G1-Emu counts) -> **107, none of them a stall**; 275 words of code
  -> 205; X 297 words -> 52, Y none -> 260 (the two lines, where they are written and the three delays). NME's load
  26.7 -> 13.7 % of a DSP; a DSP alone takes seven where it took three. Nothing it computes changed, and every
  knob's word is read by the same slow job on the same sample of its round. How (NOTES.md, "The Rotary at half its
  cycles"): two chains that take turns in `a` and `b` (the split beside the search for the slow job; a reader's
  interpolation beside the next reader's glide), so no move reads an accumulator the line before computed; a slow
  job's own words in a row through r2 (`X[JP]` is their place: the head takes the job's distance to r1 and the next
  job's place there, three lines before `bra r1`), the words it shares read by their distance from r3; the longest
  job last, running into the readers, and the readers' first line in every job's last free line; the lines and
  the delays in Y, a delay and its goal in one move; a reader in 8 computations where it was 11 (`mac d,#$11` for
  the cell and the part of a sample at once, `mpysu` for the step by that part); two address registers and two
  writes 63 on for the lines' four writes; r3 past the X words by an `lua` in the cycles the address registers
  wait anyway. The distances of `bra r1` are worked out by `build.py` from the marks `@jump` and `@job0`..`@job7`,
  and it checks every `x:(r3+$n)` against the word its comment names. `nme-modules.xml`: x-mem 3.5, y-mem 17.7,
  prog-mem 5.6 (they were 2.0, 0.0 and 0.75: figures nobody had set; the old ones would have been 20.2, 0 and 7.5).
  Checked: the DSP code alone on G1-Emu's DSP core, the old source against the new with the same sound, the same
  Fast and the same knob words on the same samples, every register else set to noise before each sample: 6 million
  samples, 8,900 knob steps, every output word the same (interpreter and JIT). In G1-Emu's bench, the build
  before against this one with `tests/same_words.py`: the demo and the 19 sounding cases of `check_rotary.py`
  (no note sent) are the same words from the first sample, 14.3 million words, four of them with a Speed step
  while it plays; on the 3.03b as `os =` the same at a lag of 12 samples. Knob steps while it plays: Doppler, Horn,
  Drum the same words within 5 ms, Tremolo within 31 ms; Rate and Speed the same to the end when the word reaches
  the DSP at the same moment in both builds (6 of 14 Rate steps, 6 of 7 Speed steps; G1_HPTRACE: within 15
  microseconds), and else the two rotors are some rounds apart from the step on, as the old build is against
  itself with 37 words more of X (five Rate steps of five). The Organ's patch is no measure of words (a played
  note: the old build against itself differs all through); old and new play it at the same level. `check_rotary.py` (17 lines), `check_morph.py` with every parameter (rack and
  3.03b), `check_live_add.py` for its patch, `check_panel_frames.py`, `check_panel_lights.py`,
  `check_web_bundle.py`, `check_nme_data.py` against the NME layer written from this tree: ok. In the bench that
  counts stalls and a DSP's missed sample clocks (`ext/build-stalls`), `organ-rotary-session.pch` on the 3.03b
  with every module and the panel: five voices and the Rotary on DSP 0 at 761 of 864 cycles (they were 856 with
  the old one); six voices on DSP 0 at 738 with the Rotary on DSP 1 at 198 (293), as the OS already placed them
  with the old figure; no clock missed in either, nor with every knob stepped and the registers poisoned
  `a5a5a5a5` or 0 under G1_HANGCHECK. Not on a real G1.
- [tools] zombieFredrik, Claude: **a distance between two labels as an immediate, `#(there-here)`** (and
  `#(there-here)/2`), in `tools/dspasm.py`: the one thing the assembler writes itself. Organ, OP4, Monk, the Reverb
  (and the Rotary) keep "the next turn's code is n words past the jump" as numbers typed in their sources, and a
  first run of `dspspace.py` over them took lines out between a jump and its labels: every such number was wrong,
  the proof (`dspsame.py` follows `bra r1` to its labels by name) saw nothing, and G1-Emu played silence (OP4) or
  another sound (Organ -12.8 dB with a third output, Monk -7.7 dB, the Reverb +23 dB): `tests/same_words.py`
  caught all four. `dspspace.py` now stops at a source that jumps by a register and has no such immediate, until
  it is told the module's build.py works the distances out (`--distances-elsewhere`), keeps a halved distance
  even, lets instructions pass a comment line of its own (a label or a branch still ends a stretch), tries two or
  three lines together, and leaves an input's or an output's word its move alone (the OS rewrites that word).
  `dspsame.py` knows one sum: the middle word of an accumulator a move has just loaded is the word loaded
  (`move x:(r3),a` / `move a1,r1` against `move x:(r3),r1`).
- [dirtyspike-b] zombieFredrik, Claude: **DirtySpkB (frame8's variant 44), DirtySpike's lighter alternative to compare
  with it** (Fredrik: "gör även en dirtyspike-alt med annan algo som har lägre cykler så får vi jämföra"): the same
  inputs, output, parameters, panel and sound with the spikes on the peaks, at **135 cycles with the pipeline's
  stalls counted (none: 135 plain), against DirtySpike's 200**. Only a moved spike's protection differs: its tip is
  rounded as Huber's |d| over e = p x (a peak follower of twice the step), with 1/(2e) from one Newton step a sample
  (no division, the work repo's `tools/dirtyspike_b_model.py`); Angle's word is tau / 512 (tau = 1/8 - a/4, made by
  the 68k) so its glide is an add and a mac and -L one shift, with a margin at both ends so the level is held at -1
  and 1 exactly. The follower falls by 1/32 a sample, not the model's 1/2048, which held a saw's jump over the whole
  period (B was silent with a saw below the top of Angle); a moved spike is still rounded away for about 125
  samples after a jump (its limit, in module.json). Of the model's three extra savings none was taken: the glides
  in turns break the first DirtySpike's words and the branch eats the gain, Shape's values in turns likewise, and
  the step from u alone saves about 4 cycles but costs 14-17 dB with Angle moved at audio rate. Checked:
  `check_dirtyspike_b.py` all ok (DirtySpike's cases on B's patches: at Angle 127 the first DirtySpike's words, 0
  samples differ in 7 runs, and DirtySpike's own in the same ROM; the formula within 0.75 %; off the harmonics,
  Shape 64, B / DirtySpike: 82 Hz the same, 330 Hz Angle 100 -52.3 / -56.1, 1.3 kHz -36.0 / -46.7, Shape 32 330
  Hz -58.1 / -53.5; the moved spike's peak 330 Hz 0.58 / 0.63, 1.3 kHz 0.11 / 0.63); check_morph
  (G1MODS_MORPH_ALL, patch 18) and check_live_add (patch 9) 0 words differ; check_nme_data, check_panel_lights,
  check_panel_frames, check_web_bundle ok; the two demos with 60 knob moves per module on the 3.03b (`os =`),
  poison a5a5a5a5 and 0: no HANG. Not played on a real G1.

## 2026-12-15

- [tools] zombieFredrik, Claude: **two tools for winning the stalls back without changing a word**.
  `tools/dspsame.py old.asm new.asm` runs both sources on symbols, every way through, and says whether they
  leave the same expression in every memory word they write, every output, r3 and r4 (a move reads before its
  instruction writes; a word read through a computed pointer depends on every write before it; an input on the
  outputs before it; the carry on every computation since): a proof for a reordering, a refusal for anything
  that is another sum. `tools/dspspace.py module.asm` uses it: at each line that waits it tries the reading
  move one to three lines later, the address register's write earlier (an `lua` with the displacements it
  passes counted again), what a line computes on a neighbouring line, two lines exchanged, a line from up to
  twelve away brought between; then every line of moves alone tries to ride on a neighbour. A try is kept when
  it assembles, `dspsame` says the same and it costs less; word 0, the nop, the last word and what a `rep`
  repeats stay. Checked: every module against itself (52 of 53; the Osc String's `rep y1` is not modelled),
  and on DirtySpike six changes by hand that must pass or fail (two independent instructions exchanged pass;
  a move carried past the write of its source, a conditional after another computation, a store through a
  walked pointer out of its turn fail). What it wins is in the entries above, a module each.
- [tools] zombieFredrik, Claude: **every module tells the OS what it costs on the chip**: `declared()` is the
  count with the pipeline's stalls (the entry below) and no margin on top (the 15 % stood for the stalls;
  `G1MODS_CYCLE_STALLS=0 G1MODS_CYCLE_MARGIN=0.15` builds the images of before, byte for byte). 51 bytes of the
  ROM change, the cycles in each type's descriptor: the sum over the modules is as it was (6,856 -> 6,924), each
  module's is its own (the Rotary 186 -> 209, DirtySpike 184 -> 200, the LPG 96 -> 109, OP4 153 -> 167, the
  Organ 94 -> 101; the Envelope 119 -> 107, ChipArp 266 -> 244). NME's layer follows (`make_nme_data.py
  --layer`: 48 load figures). Checked in G1-Emu's bench, where the OS places 106 patches (every module's own and
  the work repo's session patches) with the ROM of before and this one, by the copies of each module's code
  that ran on DSP 0: the same in 105; the Organ's five voices with a Rotary (clean on a real Key, and 867 of
  864 cycles with stalls) now has the Rotary on DSP 1; six voices as before (voices on DSP 0, the Rotary on
  DSP 1). No patch loses a voice. `check_nme_data.py` against the layer: ok; `check_web_bundle.py`: ok.
- [tools] zombieFredrik, Claude: **`cycles()` counts the DSP56300's pipeline stalls** (`tools/dspstall.py`, which
  `g1rom.cycles` now calls; `cycles(path, stalls=False)` is the count as it was, G1-Emu's). G1-Emu takes an
  instruction's cycles from the family manual's table, which is for "no interlocks with previous instructions";
  the chip waits a cycle when a move reads an accumulator the instruction before computed (arithmetic stall,
  3.6.1) or loaded (transfer stall, 3.6.2.1) and up to three when an address is formed from a register written
  less than three cycles before (A.2.4). Counted on each way through, the dearest taken; `lua` and a jump by a
  register are taken as a move's write and use (the manual does not say; switches), A.2.6.3 is left out, and a
  module that writes r3 or r4 less than three cycles before its slot is charged what the next module's word 0
  would wait. The 53 modules with DSP code: 5,940 cycles plain, 6,924 with stalls (+17 %; DirtySpike 160 -> 200,
  Triple 175 -> 215, the Rotary 161 -> 209, the Organ 81 -> 101). Nothing a build makes changes yet: what the OS
  is told is still the plain count and 15 % (the next entry up). Checked: the plain count is the old `cycles()`
  for every module and `rom-all.bin` builds byte for byte; G1-Emu's profile of ten modules' own patches with the
  work repo's `dsp_stalls.py` on it (the four without a branch to the cycle: DirtySpike +40, Fold +4, StrikeFold
  +9, TZFM +12; the others differ by the dearest way against the mean and by two rules, NOTES.md); and Clavia's
  own modules through the same rules: 5,566 instructions, **no stall in any of them** (403 of their 523 nops
  stand between a computation and the move that reads it), and the cycles each tells the OS are our plain count
  less one in 112 of 125. NOTES.md, "Pipeline stalls: what a module costs on the chip", has the rules with their
  sections, the assumptions and the table of every module. `tools/dspstall.py <module.asm>` lists a module's
  dearest way with each stall where it falls.
- [dirtyspike] zombieFredrik, Claude: **DirtySpike 190 -> 160 cycles, the same words out** (Fredrik: "kan vi ta en
  optimeringsrunda direkt"; the sound is locked since R18). Nothing it computes changed, only how the code gets at
  it, as for Fold and StrikeFold (NOTES.md, "Cheap DSP code"): the glides' states in Y and the X words in the order
  the code meets them, both read in the parallel moves of the instructions that compute (an X and a Y word in one
  where they fit); the inputs CV and Angle CV read that way; -1 as an immediate (`#$80`); the step's, m's and
  rhoM's maxima by `max` (one instruction for a `cmp` and a `tfr`); PG, PIE and E2 in four multiplies' worth of
  instructions with the register moves in their parallel slots; q = (1 - alpha) + alpha vk^2 (one exact sum for
  alpha vk^2 - alpha + 1); each power of q and of u moved out of its accumulator by the multiply that writes the
  next power there (the triangle 15 -> 11 cycles). Drive's glide is an add and a mac on its knob's word, which the
  68k now divides by 512 (`lsr.l #9`): at Drive 0 g does not move, elsewhere the glide stops up to 511 LSB of g
  apart from where it did (6e-5 of the gain). Shape's, Angle's and Level's glides keep their sub, shift and add:
  their knobs' words do not divide by 512, and the first DirtySpike's words depend on where they stop. 155 words of
  code (185), 26 of X (31), 10 of Y (6); NME's cycles 23.5 (28.0). Turns for the protection's shared values
  (step, r, k, eps, p: 39 cycles) were counted and left out: the branch (5 on both ways, 4 more on one) and
  carrying their words past each other and back into registers cost about as much as half the work saves (about
  6 cycles at best). Checked: `tests/same_words.py` against the 190-cycle build on 14 patches (a sine straight in
  at Shape 32-127, Angle 0-127, Level 60-127; Constants on CV and Angle CV; the three demo patches): the same
  words in all but the three with Drive above 0 (its glide, as above; level difference under 0.0003 dB);
  `check_dirtyspike.py` all ok, its figures R18's (the first DirtySpike 0 samples differ in all 7 runs; the
  formula within 0.40 %; No noise the same dB to the tenth); check_morph (patch 18), check_live_add (patch 9) 0
  words differ; check_nme_data, check_panel_lights, check_panel_frames, check_web_bundle ok; the three demos with
  60 knob moves per DirtySpike on the 3.03b (`os =`), poison a5a5a5a5 and 0: no HANG, the same peaks as R18.
- [Follow] zombieFredrik, Claude: **Follow at the control rate, in two turns: 71 cycles a sample -> 53 on the dearest
  tick, 10.5 % of a DSP -> 2.0 % by NME's figures** (Fredrik: "gör alla optimeringar du kan"; a pitch glide does not
  need 96 kHz). A control-rate type as a MasterOsc is: its master output is a control cell that audio-rate slaves
  read as they read a MasterOsc's. Turn A (the master's pitch and the lag) and turn B (the coefficient from Follow and
  the CV, and the output) take every other tick, so the lag steps 12,000 times a second and the output is new 12,000
  times a second (written every tick). Follow's table is made from the 96 kHz version's time constants for that rate
  (each within 0.1 %), and the hold's L is 21 octaves at it (24 at 96 kHz, the same time), so the CV reaches it as
  before. X words in each turn's order, a word the other turn owns by displacement, r2 writes S back; only r2-r5.
  `control_type` takes `masters=` now, and `connection_routine` passes the part to `$124228` for a control-rate
  type's master input: with the 0 it passed (an audio type's) a control type's plugged master input read 0, and its
  slave stood still (unplugged it read E4 either way); the bytes for audio types are unchanged. 20 X words, 81 P
  words, the package 18 bytes smaller. Checked in G1-Emu: `check_follow.py` with the same table: tau up and down at
  Follow 96 5.6/5.6 ms, 80 13.5/13.5, 72 22.3/22.3, 64 34.1/34.1, 48 89.0/89.0, 32 215.6/215.5, 24 356/356, 20
  575/575, 16 1.21/1.21 s, 12 2.94/2.94, 8 7.72/7.72, 4 23.97/23.98, 1 56.74/56.89 s (t50 and t90 up to 0.1 ms
  later than at 96 kHz: the output's half-rate step), no stall; Follow 0 holds within 0.049 cent and goes on at
  Follow 64's tau; Follow 24 with the CV at -40 holds within 0.032 cent and goes on at Follow 24's; CV +-8 as Follow
  72 and 24; nothing in Mst E4; Follow 127 within 0.020 cent of the master. `check_morph.py` (`G1MODS_MORPH_ALL=1`,
  patch 18), `check_live_add.py` (patch 9: live as whole, 0 words differ), `check_panel_lights.py`,
  `check_panel_frames.py`, `check_web_bundle.py`, `check_nme_data.py` against NME's layer (branch `follow-cycles`:
  the cycles 10.5 -> 2.0). The demo with Follow, CV amt and Knob 1 moved on the 3.03b as `os =`, poison a5a5a5a5
  and 0: no HANG, the two recordings the same. Not on a real G1.
- [tests] zombieFredrik, Claude: **`tests/same_words.py old-rom new-rom patch.pch [arguments]`**: a patch on two builds,
  every output word for word (the same; the same a whole number of samples apart; the same from some moment on; or
  different, with the levels in dB and where). It is what the four cycle rewrites below (TZFM, PLL, LPG, Cartesian)
  were compared with; its head says what such a patch has to be (no note followed, no knob turned, two clocks from
  one source) and why. Tried on the four modules' own patches without a note against the tree before them (5ef1105):
  TZFM and the LPG the same words, the PLL 5 samples apart and Cartesian 1, on both outputs.
- [cartesian] zombieFredrik, Claude: **Cartesian's dearest tick from 189 cycles to 161, the same values out, tick for
  tick** (control rate; NME's load 7.0 -> 5.9 % of a DSP; a tick without an event 86 -> 81). One event a tick as
  before, done in the tick it comes in: nothing is spread over ticks, so Out, Gate, X and Y still change together.
  The words an event meets (the gate's owner, the mode, the path, the paths Clk Y has added, the step) lie after the
  inputs' six in that order and are read through r2 as it goes on from them; the step a search starts from comes
  as q + 1, so the window is turned by one shift (a path's Clk Y, which starts on the step itself, reads S as it is:
  no "step before"; a start reads 0 for 16); the three edge detectors are six instructions each (seven); the XY
  ways point r2 at the path themselves (`move r3,r2`, `lua (r3+$2),r2`) and the whole window is taken unmasked; an
  event leaves the gate's owner, the cell Out plays and the cell in b, x1 and y0, and falls into the outputs (the
  tick without an event reads the three and jumps); the clocks are read again, and Out written, in the parallel
  moves of instructions that compute; a logic high is an immediate; the data's end is two adds (two `lua` were 6
  cycles). X 116 -> 112 words (four constants gone; Path's table is written mode first), code 186 -> 193 words (the
  XY Clk Y way has its own copy of the mask). The 68k switch routine is as it was (through `m68k()`; ON still 18
  words under the first window). The ways now: a clock in XY 161 (X and Y the same), Clk X on a path 158, a start
  156, Clk Y on a path 148 (was the dearest, 189). `check_cartesian.py`: every reading as the model's, as before
  (the sixteen paths, the switches, Wait, Rst, the gate, the step LEDs). Its 31 recordings against the build
  before: 20 the same 24-bit words on all four outputs from the first sample, 4 the same words 1 or 5 samples
  apart; in the 7 that take Clk Y from an LFO Clavia's ClkGen starts 496 samples earlier and the LFO 504 later in
  the new build (both recorded: the inputs differ, not the module), so those are judged by the model alone. For
  two clocks word for word, eight patches with Clk Y and Rst from ClkDivs of the one ClkGen (XY and paths 3, 7, 9
  and 16, cells off, Wait, Rst, both clocks on one edge): the same 24-bit words on all four outputs from the first sample, 4 s each. `check_morph.py` (`G1MODS_MORPH_ALL=1`,
  patches 17 and 18) and `check_live_add.py` (patch 9) on the rack ROM and the 3.03b, `check_panel_lights.py`,
  `check_panel_frames.py`, `check_web_bundle.py`, `check_nme_data.py` against NME's layer (branch `pll-cycles`).
  `check_leds.py` has no case for a row of step LEDs (they are in `check_cartesian.py`). The demo with values,
  switches, Path, Range and Off turned while it plays on the 3.03b as `os =`, registers poisoned a5a5a5a5 and 0: no
  HANG, the same recording both ways. Not on a real G1. Left: the detectors' 18 cycles a tick, the row's mask
  (7 cycles on the XY ways), and an event spread over two ticks, which would move the step a tick after its clock.
- [lpg] zombieFredrik, Claude: **the LPG from 96 cycles to 83, the same words out** (NME's load 14.2 -> 12.3 % of a
  DSP). It already ran in four turns; what was left was where its words lie. Each turn's words are in the order it
  meets them and read through r2, most in the parallel move of an instruction that computes (Ping and CV too), a
  word a turn reads and then writes stays under r2 meanwhile, and only a word another turn owns is read by
  displacement (23 such moves, 2 cycles each, were 39); turn 1 works out the cutoff's factor before the gate's
  amount, so the ping's count and Ping come last and the way without a ping skips nothing; the sample's eight words
  are the last of the data and read through r3 itself, which so ends past the data (the `lua` to them is the one
  that was there; the five instructions that added the data's length to r3 are gone, and its word); the turn's
  distance goes straight to r1 (`move x:(r3),r1`); a `tst` after an `add` that left the comparison is gone. The four
  turns are 39, 37, 39 and 38 cycles (45, 44, 43, 45), the sample's part 38 (44), the jump 6 (7). X 39 -> 38 words
  (the LED's word is 4), code 180 -> 164. Compared with the build before on twelve patches that follow no note (a
  ClkGen at Ping, an LFO or a Constant at CV, In a sine, a saw, a pulse or nothing; Level, VCA, Decay, Ring and Ping
  from bottom to top), 2 s each: the same 24-bit words from the first sample in all twelve. `check_lpg.py`: every
  figure the same (the ping's strike and decay, Ring, the Ping knob, Level's glide: the largest jump 0.000045);
  seven of its eleven recordings are the same words, the three with a note the same words 24 samples apart (the
  note-on reaches the synth a quarter of a millisecond apart), the one with Level turned within 0.0001 dB.
  `check_leds.py lpg`, `check_morph.py` (`G1MODS_MORPH_ALL=1`, patch 4) and `check_live_add.py` (patch 3) on the rack
  ROM and the 3.03b, `check_panel_lights.py`, `check_web_bundle.py`, `check_nme_data.py` against NME's layer (branch
  `pll-cycles`). The demo with notes and all five knobs moving on the 3.03b as `os =`, registers poisoned a5a5a5a5
  and 0: no HANG, the same recording both ways. Not on a real G1. Left: the turns' own sums (a turn is 37-39 of
  the 83, and each has 5 cycles of finding its words and naming the next turn).
- [pll] zombieFredrik, Claude: **the PLL from 91 cycles to 50, the same words out** (NME's load 13.4 -> 7.4 % of a
  DSP; a sample without an edge 49 -> 32). No sum changed and nothing was spread over samples (the loop is as tight
  as it was: no lock time to trade). The filters run first and the NCO after the edge is known, so on an edge its new
  P and its wraps are still in a and b when the detector wants them (they were written and read back by
  displacement), and the way without an edge takes the jump and writes them itself; the wraps are counted in H's
  own unit (a wrap adds H, an edge compares with H) and a wrap is the add's extension bit (`ifes`), which spares the
  1/8 and a compare; the three low-passes lie by turns in X and Y, each read, and the one before it written, in an
  instruction that computes; -1, +1 and 0 are immediates in parallel moves; H lies last in X, read first by
  displacement, so the edge writes it under the pointer; the LED's word is the wraps less one, lit at 0
  (`led_routine(zero=True)`: `seq`), dark until an edge has come. X 12 -> 7 words, Y 4, code 74 -> 52 words.
  `tools/dspasm.py` assembles the instructions above its index (a move in X and one in Y in one instruction, a
  move to an address register) by disassembling the 45,056 words above it that end in the instruction's byte;
  `audio_type(led=)` takes a dict as `control_type`'s. NOTES.md, "Cheap DSP code". Compared with the build before
  on thirteen patches that follow no note (the OscA's KBT off; Mst itself on the right output, the slave on the
  left): Rate 0, 16, 64, 127, the input a saw, a sine and a pulse from far below E4 to far above (no wrap and two
  wraps: both pushes), a CV from a Constant and from an LFO, nothing in In, 2 s each: the same 24-bit words on both
  outputs from the first sample in twelve, and in the thirteenth (the LFO) the same words 551 samples apart on
  every output, the OscA's included (the patch starts apart, not the module). The LED's messages on the PC Port:
  the same in three patches (locked, holding beside the input, slipping). `check_pll.py`: lock within 0.1
  semitone after 31 ms at Rate 64 and 514 ms at Rate 16, each period within 0.54 cent, as before; every other
  figure the same but one pitch reading (-0.02 -> -0.04 cent). `check_leds.py pll`, `check_morph.py`
  (`G1MODS_MORPH_ALL=1`, patch 16, rack and 3.03b), `check_panel_lights.py`, `check_web_bundle.py`,
  `check_nme_data.py` against NME's layer (branch `pll-cycles`). The demo with Rate and the OscA's pitch moving on
  the 3.03b as `os =`, registers poisoned a5a5a5a5 and 0: no HANG, the same recording both ways. Not on a real G1.
- [tzfm] zombieFredrik, Claude: **TZFM from 60 cycles to 44, the same words out** (NME's load 8.8 -> 6.5 % of a DSP).
  Nothing in the sums changed, only where the words come from: every word of data is read or written in the parallel
  move of an instruction that computes, and so are CV, FM and Sync (the OS puts an input's address into the word and
  keeps its low byte, the instruction: Clavia's own modules read inputs that way); a word read and then written
  stays under its pointer meanwhile, `(r3)` then `(r3)+`, where a move by displacement was 2 cycles (Sync's last
  value, the last output); the phase and the two constants lie in Y (3 words; X 10 -> 7), so X and Y each go on while
  the other waits; Index and CV amt come halved and Feedback quartered from their 68k routines, which was a shift each
  in the code (the value has sixteen zeros under it: no bit is lost); `tst` after a shift that already left the sign;
  `sub x0,a` for `move x0,b` / `sub b,a`. Compared with the build before it on ten patches with nothing following a
  note (the MasterOsc's and the OscA's KBT off: Pitch, Fine, Index, Feedback, a CV from an LFO and from a Constant
  below and above 0, FM and Sync in and out, no master, everything at its top and at its bottom), 1 s each: the same
  24-bit words on both outputs, sample for sample, in the seven with Sync, with Feedback or with FM, and in the three
  where the oscillator runs free the same words 5, 20 and 26 samples apart (where its phase starts: the patch's
  upload is 13 words shorter). With knobs turned while it plays (Pitch, Fine, Index, Feedback, CV amt) the two differ
  for at most 3 ms after a step and are the same words again from the next Sync edge (a knob's word lands a sample
  or so apart); levels within 0.0001 dB. `check_tzfm.py`: every figure as before. `check_morph.py`
  (`G1MODS_MORPH_ALL=1`, patch 3) and `check_live_add.py` (patch 3) on the rack ROM and the 3.03b,
  `check_panel_lights.py`, `check_web_bundle.py`, `check_nme_data.py` against NME's layer (branch `pll-cycles`; only
  the cycles change). The demo with all five knobs moving on the 3.03b as `os =`, registers poisoned a5a5a5a5 and 0:
  no HANG, the same recording both ways. Not on a real G1.
- [Fold, StrikeFold] zombieFredrik, Claude: **half the cycles, the same words out.** Fold 93 -> 49 cycles on its
  dearest way (13.7 -> 7.3 % of a DSP in NME's figure), StrikeFold 143 -> 71 (21.1 -> 10.5 %). Nothing they compute
  changed; parameters, connectors, types and panels are as they were. Where the cycles went (NOTES.md, "Fold and
  StrikeFold at half their cycles"): *no branch* (StrikeFold's strike and its hold to -3..3 are conditional
  instructions, 31 cycles -> 9; the CV's "not below 0" is CV + |CV|); *Mode's word is the library's entry*, called
  by `jsr (r1)`, in place of a test, a branch and two calls (the 68k writes fold_core's or wrap_core's address:
  `entry_word` in the two build.py); *every word read in a parallel move*: X in the order the code meets it, the
  glides' states, the envelope and the DC blocker's state in Y (`y_init`; r4 waits on a state while r3 goes on),
  the inputs read beside an operation; *the library* (`lib/foldcore.asm`, 30 -> 28 words) takes its words from r3
  and r4 as they come (it read five by displacement through r2), keeps the caller's Out and multiplies by it,
  38 -> 23 cycles with its `rts` (by the count below); *Fold's and Symm's glides* are an add and a mac on a knob
  word that is the value / 512 (`value << 7`, `value << 5`: the same to the bit as s + (K - s) / 512). Code: Fold
  35 -> 24 words, StrikeFold 79 -> 46; X 14 -> 11 and 21 -> 18 words, Y 0 -> 4 and 5. The 68k package is 194 bytes
  larger (48,700 -> 48,894: the parameter laws of the two shifts and of Mode's address), 260 bytes less are left
  in the flash (91,984). A glide in turns (a knob a sample) was counted and is dearer: the turn's branches cost
  more than the two glides they would spare.
  *The count*: `g1rom.cycles()` took a call for 4, the routine with its `rts` as 1, and 4 more; G1-Emu's profile
  (`G1_CYCPROF=0 G1_JITBLOCK=1`) says 3 for the `jsr`, a `jsr (r1)` too, and 3 for the `rts`, and that is what it
  counts now: 3 of the cycles each module lost (the old code is 90 and 140 by it). The profile's own sum for the
  new code, the demos playing: 49.00 and 71.00 cycles a sample (Fold wrapping 46). It reads a `jsr (r1)`'s
  entries after `@to`, as a `bra r1`'s labels; `make_nme_data.py` finds the library of such a call.
  *The assembler*: `tools/dspasm.py` looks up an instruction its index leaves out ($600000 up: a double move,
  `x:(r3)+,a y:(r4),y0`, or a memory move to an address register) by dspdis among the words with its operation's
  low byte, when a source has one.
  *The same words*: the build before (next, 5ef1105) and this one in G1-Emu's bench, each recording compared word
  for word (24 bits). Fold: 17 settings with a fixed signal through an AudioIn (Fold 0 to 127, Symm 16 to 127, Out
  0, 1, 64, 110, 127, both modes) the same at lag 0; its demo and 5 more settings with the OscA, 7 with three
  oscillators (In, CV, Symm CV; CV amt and Symm amt 0 to 127, both modes), the module before it into CV (its word
  0): the same at one lag each (a build's patch starts some samples sooner). StrikeFold: 17 settings with the OscA
  (Fold 0, 19, 38, 60, 100, 127, Symm, wrap, Out 0, 1, 64, 110), 6 with three oscillators, 8 with its strikes from
  an oscillator in the chain (Decay 0, 70, 96, 115, 127; with CV and Symm CV; wrap), the module before it into
  Strike, DirtySpike into it with its Symm swept (check_dirtyspike's pair): the same at one lag each; a strike
  from the keyboard at Decay 70, 96 and 115: the same. The knobs moved by the editor's messages with a constant
  at In, a step each 120 ms (Fold, Symm, Mode, Out; 18 and 17 steps): the same words in every stretch between two
  steps, each at a lag of its own (-28 to +23 samples: when a step reaches the DSP is the 68k's matter). Out
  stepped 72 times while the sound plays (three runs: Fold with the fixed signal and with the OscA, StrikeFold with
  the OscA): the steps that reached the DSP on the same sample in both builds (2 of Fold's with the fixed signal,
  10 of StrikeFold's; rising and falling) give the same words through the glide; the others differ for at most 38
  ms after the step, by at most 6 % of the signal's peak (a step up to 28 samples apart on a glide of 5 ms), and
  are the same words again before the next. Through an AudioIn StrikeFold's recordings differ (11 settings of 12;
  they were the same before the library's last three cycles went), and so do two builds of one DSP code (this one
  with `G1MODS_PARAMS=own`, Fold at 96): an AudioIn's recordings are no measure (NOTES.md).
  With a played note (the demos, note 60; a struck StrikeFold; StrikeFold at Fold 100) the note-on's moment
  differs: peaks and RMS the same to 0.001 dB, the 40 largest partials within 0.03 dB.
  `check_fold.py` (15 of 15) and `check_strikefold.py` (11 of 11; its library case now looks for `jsr (r1)` in a
  chain and fold_core's address in that DSP's X memory) pass, and run on the build before they print the same
  figures line for line but the residues that move with the phase a played note starts at (a second harmonic
  at -99 or -90 dB, a mean of 0.00002 or 0.0001 of the peak, 555 or 554 jumps); the glides' largest step is
  0.000015 and 0.000023 in both. `check_morph.py` (`G1MODS_MORPH_ALL=1`, patch 3: ctrl-send, fold, tzfm,
  strikefold; 22 parameters, 0 differ, rack and 3.03b); `check_live_add.py` (patch 3); `check_dirtyspike.py`;
  `check_panel_lights.py`, `check_panel_frames.py`, `check_web_bundle.py`, `check_nme_data.py` against NME's layer
  (branch `fold-cycles`: only the two cycles change). The demos with every knob moving (120 and 136 moves, Mode
  among them, StrikeFold struck six times) on the 3.03b as `os =`, the 68k's registers poisoned a5a5a5a5 and 0:
  no HANG, the same recording both
  ways. Not on a real G1: there `move a1,a` and a P address in an X word are to be heard first.
- [Follow] zombieFredrik, Claude: **Follow lets go at the bottom, as the DPO's does** (Fredrik, from its manual: at 0
  % FOLLOW VCO A is independent of VCO B). The law is a table now: 127 at once, 126 to 24 as before (1 ms to 0.36 s,
  12 steps an octave), below 24 a curve that leaves that line without a bend (1.5 s at 15, 7.7 s at 8, 24 s at 4, 57
  s at 1), and at 0 the hold: g is 0 and the output stays on the pitch it had; a CV that takes Follow below 0 holds
  too, and raised again it glides on from there. g is applied as a shift of the 48-bit product (S += ((V - S)(1 - F /
  2)) 2^-s), so the slow end keeps all its digits (a 24-bit g had 1 or 2 bits left there). The log's cubic is a
  quintic and the power's a quartic (0.02 and 0.01 cent): a held output is the old pitch within those, and with the
  cubic it was 0.6 cent off and moved with the master. 62 -> 71 cycles, 12 -> 15 X words, the package (510 bytes
  for Follow), a 512-byte table in the flash. `check_follow.py` rewritten (each step a run of its own, Follow at 127
  until 50 ms before it; tau fitted to the glide, the LFO slowed to 5.8 s a half for the slow end): tau up and down
  at Follow 96 5.6/5.6 ms, 80 13.5/13.5, 72 22.3/22.3, 64 34.1/34.1, 48 89.0/89.0, 32 215.5/215.5, 24 356/356, 20
  575/575, 16 1.21/1.21 s, 12 2.94/2.94, 8 7.72/7.72, 4 23.97/23.97, 1 56.74/56.74 s, each the one-pole's within
  0.1 %, up/down 1.000 (0.998 with the cubic), no stall; Follow 0 holds within 0.032 cent for a second while the
  master is an octave away, and Follow 64 then glides on at its tau; Follow 24 with the CV at -40 the same (0.030
  cent, on at Follow 24's tau); CV +-8, nothing in Mst, moving knobs as before. `check_morph.py`
  (`G1MODS_MORPH_ALL=1`, patch 18, rack and 3.03b), `check_panel_lights.py`, `check_panel_frames.py`,
  `check_web_bundle.py`, `check_nme_data.py` against NME's layer (branch `follow-hold`; only the cycles change).
  The demo with Follow, CV amt and Knob 1 moved, Follow at 0 for a while, on the 3.03b as `os =` with the
  registers poisoned a5a5a5a5 and 0: no HANG, the same recording both ways. Not on a real G1.
- [strikefold] zombieFredrik, Claude: **its display draws the VCA**: the fold-display gets `vca="0.3" hold="3"` (NME 6684f20 reads them): below 0.3 of Fold only the level moves (at 0 nothing), then the folds, the top held as the sound has it. Fredrik: the old picture showed folds where the module was silent.
- [dirtyspike] zombieFredrik, Claude: **DirtySpike: the first spike back, only a moved spike protected; Drive
  glides.** R17's smooth bump (the entry below) is withdrawn: Fredrik played it on a plain OscA sine and it sounded
  nothing like the first DirtySpike ("hela modulen låter skit"): the model changed the formula (a flat-topped bump,
  a crossfade for Shape 0-64) and lost the sound. Now the first formula is kept, S = F(u - L) - F(u + L), F(d) =
  v q^15, v = 1 - |d| held to 0..1, q = 1 - alpha (1 - vk^2), and only q's variable vk is protected: vk = max(0,
  1 - zr), zr = z + p max(0, eps - z)^2 / (2 eps), z = k |d|; step = max(|u - u1| + |L - L1|, the same a sample
  ago) (L's own motion counts: the mod bus moves Angle at audio rate), r = DUMIN / max(alpha step, DUMIN / 64), k
  = 1 - p (1 - min(1, r)), eps = EPS0 / max(1, r), p = min(1, 16 (1 - |L|)) (the work repo's
  `tools/dirtyspike_aa_model.py`, spike() and shape()). At Angle 127 (and 0) p = 0 and the output is the first
  DirtySpike (3558474) word for word: written in v (X = PG v, W = max(0, v - X + E2), vk = max(0, v - X + PG - W
  W2)), every term with p in it is 0 there. One reciprocal a sample in place of a division: m = x 2^e by clb and
  normf, a cubic in x (within 0.18 %). The second half's limiter: T - 1.5 S goes into the multiply held, as the
  first DirtySpike's, and what was cut is added after it; y over 1 takes Level on its own (|y| reaches 1.5 where a
  moved spike meets the triangle's other sign). Drive glides now as the other knobs (Fredrik heard zipper noise
  on it). Off the harmonics, a sine at Shape 64, Angle 127 / 100 / 70, bench (the model's; the first formula's): 82
  Hz -54.0 / -55.5 / -57.5 (-54.0 / -55.5 / -56.0; -54.0 / -55.6 / -56.1); 330 Hz -62.4 / -56.1 / -55.1 (-62.5 /
  -53.8 / -53.6; -62.5 / -26.7 / -24.5); 1.3 kHz -59.2 / -46.7 / -37.6 (-59.4 / -44.9 / -36.2; -59.4 / -10.3 /
  -7.7); Shape 32 at 330 Hz -67.0 / -53.5 / -49.1 (first -67.3 / -43.3 / -38.2), Shape 127 -70.7 / -69.0 / -69.2
  (first -71.2 / -43.7 / -42.8). A moved spike's peak falls
  where the wave is steep (0.64 of the full level for a 349 Hz sine below Angle 120, 0.32 at 1.3 kHz and Angle 70):
  band-limited. 190 cycles (103 for the first DirtySpike, 124 for R17), 185 words, 31 of X and 6 of Y: X words
  read in parallel moves, the reciprocal's cubic in x itself (no offset), -p from the limiter, the Shape glide's
  move folded. `check_dirtyspike.py`: the model is the new one (bench within 1 % of the full level); a new case,
  the first DirtySpike word for word at Angle 127 (3558474 built from Git into a scratch ROM, Shape 0-127 and the
  demo); No noise prints the first formula's figure beside the model's; the glide steps Drive too, and Angle at
  Shape 0 (turned over) again; Shape 127's turning points counted as before R17. All ok (the
  formula within 0.40 %; the first DirtySpike 0 samples differ in all 7 runs); check_morph (patch 18) and
  check_live_add (patch 9) 0 words differ; check_nme_data, check_panel_lights, check_panel_frames,
  check_web_bundle ok; the three demos with 60 knob moves per DirtySpike on the 3.03b (`os =`), poison a5a5a5a5
  and 0: no HANG.
- [dirtyspike] zombieFredrik, Claude: **DirtySpike's spikes no longer alias** (Fredrik heard noise, "det brusar").
  Measured with an exact f0 (a rough f0 counts the high harmonics as noise and made it look the same at every
  pitch): a sine through Shape 64 below Angle 127 put -27 dB of the sound off the harmonics at 330 Hz and -8 dB at
  1.3 kHz, and the float formula gives the same, so it was the spike, not the arithmetic: (1 - |u - L|)^31 has a
  corner at its tip, and its width in time shrinks with the wave's slope and pitch to a sample or two. Now each
  spike is a smooth bump with no corner, (1 - (t q)^2)^16 with q = 16 Q |d| held to 1, whose width follows the
  wave's step: Q = RC / max(du, DUMIN), du the larger of the wave's last two steps (two X words kept from sample to
  sample), so a bump is never narrower than two steps of the wave; a slow wave keeps the first DirtySpike's width
  (12 degrees of a sine at the top, its top a little flatter). Shape's first half is y1 = u + t (S - u) (the sine
  at 0, the spikes at 64), its second half y1 + cc (T - 1.5 y1) as before but made at a quarter, so nothing is held
  (it reaches 1.5 where a moved spike meets the triangle's other sign; Level's word is twice the level). Angle 127
  is no longer the first version word for word. The float reference is the work repo's
  `tools/dirtyspike_aa_model.py`; one 14-step division a sample (13 bits of Q: 16 would take 0.3 dB off the noise
  at 1.3 kHz). Off the harmonics, a sine at Shape 64, Angle 127 / 100 / 70, bench (the formula's for a pure sine):
  82 Hz -54.5 / -57.0 / -58.7 (-54.4 / -57.0 / -57.5); 330 Hz -61.3 / -59.4 / -58.9 (was -59 / -26.6 / -24.4);
  1.3 kHz -42.1 / -57.4 / -58.6 (was -60 / -10.2 / -7.7); Shape 32 and 127 at 330 Hz -66 to -70. A saw still
  aliases at its jump (-18 dB at 349 Hz, Angle 127 and 100; -31 at 70). Cycles cut while at it, the sound the
  same: 124 (135 as first written, 103 before), 106 words, 21 of X and 3 of Y: X words read in the parallel moves
  of the instructions that compute, the maxima as a + max(b - a, 0) so the last add leaves the carry clear (no
  `andi`), t q squared in place of alpha q^2, the Level knob's words in the mix's moves. `check_dirtyspike.py`:
  the formula is the new one (bench within 0.43 % of the full level for Shape 0-127 by Angle 127-0); a No noise
  case (exact f0 by a least-squares line through the zero crossings, a pure-Python FFT of 2^17, within 4 dB of the
  formula's and under -40 dB at 330 Hz below Angle 127); the saw's figure printed; Shape 127's turning points
  counted above 2 % of the peak (the flat top leaves a ripple under 1 % in the notch); Angle's glide at Shape 64
  (at Shape 0 Angle now does nothing); the saw sweep leaves out the jump's two samples (its step widens the bump
  there). All ok; check_morph and check_live_add on the DirtySpike patches 0 words differ; demos with knobs moving
  on the 3.03b (`os =`), poison a5a5a5a5 and 0: no HANG.
- [dirtyspike] zombieFredrik, Claude: **DirtySpike rebuilt with an Angle and a Drive** (Fredrik's decision after the
  measurement below: a memoryless shaper puts its spike where the input peaks, so a fold after it can only swap
  spikes, never move one). Angle (parameter 3, default 127) is the level on the input at which the spikes form, with
  an Angle CV input (2, bipolar) and Angle amt (4): two narrowing bumps, a positive one where u = L and a negative
  one where u = -L, each the old spike u q^15 made of its own variable (1 - |u - L| and |u + L| - 1, held to one
  side). At 127 (L = 1) it is the old module word for word; turned down each spike becomes a pair sliding apart
  towards the zero crossings, where the positive and the negative ones meet and cancel, and past them they cross
  (at 0 the spikes are upside down on the peaks). With a saw the spike at the jump travels the whole cycle (its
  negative twin the other way). A hypothesis about the DPO's Angle, to be checked on Fredrik's DPO. Drive
  (parameter 5, default 0 = the old gain): u = In x 4 (1 + 3 Drive / 127), held to -1..1, so an input at a quarter
  of an oscillator's level still makes the spike (Fredrik's first use: a sine after StrikeFold at Fold 27 made
  nothing; at 60 % of full level the old u^31 was gone). Shape, CV amt and Level keep their indexes. Panel five
  rows: Shape big, Angle, Drive, Level; the two CV pairs on the bottom row with In and Out. Cost 103 cycles (was
  72), 102 words, 16 of X and 3 of Y: the two spikes' q^15 made side by side in a and b, the triangle last (its sums
  in the same order, so the old words hold), u kept in r1 (audio rate). The package grows by 212 bytes. Checked in
  G1-Emu: the old ROM and the new at Angle 127 give the same words (Shape 0, 32, 64, 96, 111, 127 and the demo, 86,000
  samples each, at the lag the boots differ by); `check_dirtyspike.py` (the old cases at Angle 127, all ok, and new
  ones: the output within 0.0036 of the full level of the formula's for Shape 0-127 by Angle 127-0; Angle swept
  with a sine, every spike within 4.1 deg of the formula's place, two of each sign in every period with L in
  0.05-0.97, the positive ones seen from 1 to 359 deg, at most 3.9 deg a period; with a saw within 3.7 deg, one of
  each sign, seen from 5 to 355 deg, 402 of 404 steps with L; the peak 0.81-0.92 of the output's, 0.50 where they
  meet; Angle CV beyond either end is the end's words, Angle amt 0 nothing; Drive at 25/50/75/100/150 % input: the
  spike gone at Drive 0 below full level, back with Drive 127/43/14 (peak 1.00, high share 0.55/0.52/0.54 of 0.55),
  150 % clipped to the full level; 86 knob moves on both DirtySpikes, no HANG). The demo `dirtyspike-angle.pch` is
  new (one LFO on Angle of a sine's and a saw's DirtySpike); the StrikeFold-first case of the earlier entry today is gone with
  its patch. `check_morph.py` (`G1MODS_MORPH_ALL=1`, its patch 18), `check_live_add.py` (its patch 9),
  `check_nme_data.py` against NME's layer (branch `dirtyspike-angle`), `check_panel_lights.py`,
  `check_panel_frames.py`, `check_web_bundle.py`; the three demos with their knobs moving on the 3.03b (`os =`,
  all+panel, poison a5a5a5a5 and 0): no HANG. Not on a real G1.
- [Fix] zombieFredrik, Claude: **Mix1-1A's Ch 1 follows a morph as a switch** (Animatek's module, a commit of its own
  so it can be backed out): its +$10 was the Mixer (3)'s level law, which moved smoothly through the level curve and
  turned Ch 1 on a third of the way through a morph from 0 to 1. `mixer3_morph_law` gives a Mixer-based type's
  switches the OS's stepped table law ($11554C) over the Mixer's own words; Level keeps the Mixer's law. The last
  WRONG of `G1MODS_MORPH_ALL`: patch 1 now 0 differ on the rack and the 3.03b; check_mix1_1a OK.
- [Follow] zombieFredrik, Claude: **Follow, a glide on a master line** (frame8's variant 43, audio; Fredrik: the
  PLL captures and settles but does not glide, "den ska ju glida som den gjorde innan"). Mst and CV in, Mst out; Follow
  (127 at once, 126 to 0 a time constant of 1 ms to 1.45 s, 12 steps an octave) and CV amt (a full CV 16 octaves of the
  time). From TZFM's Lag of 256a7fc, a one-pole on the pitch in 48 bits, but the log is a cubic within the octave (1.1
  cents, exact at both ends: continuous across octaves) where Lag had Mitchell's straight line, and the output is the
  master times 2^(S - V), the way still to go (a cubic, 0.25 cent), so a held pitch is the master's whatever the log's
  error. With Mitchell's line both ways the glide in cents is not the same up and down (worked out, not measured:
  halfway an octave up at 0.53 tau, down at 0.88). 60 cycles, 12 X words, 58 P words; the package grows by 490
  bytes (48,468 of 65,536 with the R images' options). Checked in G1-Emu: `check_follow.py` (a MasterOsc stepped an octave by an LFO's square, a
  slave on it and one behind Follow): Follow 127 within 0.04 cent of the master through the steps; t50/t90 up and
  down at Follow 96 (4.0/12.9 and 3.8/12.8 ms), 80 (9.5/31.1, 9.3/31.0), 64 (23.8/78.7, 23.6/78.6), 48 (61.9/205.2,
  61.8/205.3), 32 (150/497, 150/498), 16 (380/1258, 378/1258), 0 (995/3298, 993/3302), each within 1 % of the
  one-pole's, t90 - t50 up/down 0.997-0.998; no stall (Follow 48 ends 0.003 and 0.006 cent off, Follow 0 3.4 cents 8.5 s
  after the step up, a one-pole's 3.4); CV +-8 as Follow 72 and 24 (22.4 against 22.3 ms, 354 against 357);
  nothing in Mst E4 (-0.05 cent); Follow moved while it glides, no HANG. `check_morph.py` (`G1MODS_MORPH_ALL=1`,
  its patch 16, rack and 3.03b), `check_panel_lights.py`, `check_panel_frames.py`, `check_web_bundle.py`,
  `check_nme_data.py` against NME's layer (branch `follow`). A lab image F (3.03b, all+panel, through the Key's boot
  ROM onto R8's flash) plays `follow.pch` with Follow, CV amt and Knob 1 moved: no HANG. Not on a real G1.
- [dirtyspike] zombieFredrik, Claude: **the DPO's Angle the other way round: a fold with Symm swept before the spike.**
  The coordinator's hypothesis (2026-12-15): on the DPO, Angle moves the core before the spike is shaped, and a
  triangle crossing the fold's levels moves those points in time as the offset changes. Measured in G1-Emu with
  `dirtyspike-angle.pch` (an OscA's triangle into StrikeFold at Fold 88, an LFO on Symm CV, DirtySpike at 64 after
  it), each spike followed from one period to the next: a spike now glides, 81 deg at most before it is gone and
  another takes over (two or three a period), where with the spike before the fold none moved at all. With the
  triangle (and with a sine) they move in pairs, apart and together, steps both with the CV and against it (two
  thirds with it): a pulse width in time. With the OscA's saw all of them move one way (every step measured, against
  the CV), up to 101 deg each, the next taking over: a march round the cycle as long as the CV moves one way. No single spike goes round the
  whole cycle, so StrikeFold's Symm keeps its name. Fold at 72 does the same (about 84 deg). `check_dirtyspike.py`
  measures it (a new case); the demo played on the 3.03b lab image (label S) with its knobs moving, no hang.

- [Fold, StrikeFold] zombieFredrik, Claude: **a CV on Symm, and Symm's range a whole turn of the fold**, after the
  DPO's Angle (its manual: Angle pushes the folder's input to one side; with a spike going in, swept slowly, it "will
  push the Spike shape through-out the entire wave cycle"). Each gains a Symm CV input (bipolar) and Symm amt (Fold's
  input 2 and parameter 5, StrikeFold's input 3 and parameter 6, after the old ones: old patches keep their places).
  Symm was an offset of 0 to 0.5 (an eighth of the fold's period of 4), so it could only tilt the wave: it is 0 to 4
  now (value / 32; 0 is still none, 64 the wave turned over), and Symm CV adds up to 4 either way at Symm amt 127
  (an LFO's full swing: twice round the fold each way). In StrikeFold the offset comes after the top's hold, so the
  flattened top turns with it. Panels five rows high: the Fold CV and Symm CV pairs on a bottom row with In and Out
  (house rules: several modulation inputs make a row of their own); StrikeFold's Strike and its LED at the top left.
  Cost: Fold 93 cycles (was 89), StrikeFold 143 (was 139). Measured in G1-Emu, DirtySpike's spike into StrikeFold with
  an LFO on Symm CV: each period the part above the mean (the duty) goes from 0.14 to 0.86, and the peak sits at the
  spike (about 85 deg) or at the turned-over one (about 265 deg), jumping between them as the offset passes a quarter
  of the fold: a deep pulse width modulation and a move by half a cycle, not a glide of the spike round the cycle
  (an offset into a symmetric fold cannot move a feature in time; model and bench agree). So Symm keeps its name.
  Checked by `check_fold.py` (new: Symm 64 is Symm 0 turned over, sample for sample; Symm CV +-1/32 is Symm 16's and
  Symm 112's wave, Symm amt 0 none), `check_strikefold.py` (the same at Fold 127, past the hold), `check_dirtyspike.py`
  (the sweep above, `dirtyspike-strikefold.pch`), `check_morph.py` (`G1MODS_MORPH_ALL=1`, their patch),
  `check_nme_data.py`, `check_panel_lights.py` and `check_leds.py strikefold` (Strike's LED kept), `check_panel_frames.py`,
  `check_web_bundle.py`; and in a 3.03b lab image flashed through the Key's boot ROM (label S) the four demos played with
  their knobs moving, no hang. The demos (`fold.pch`, `strikefold.pch`) are
  unchanged: their new input is free and their new parameter 0. Not played on a real G1.

- [dirtyspike] zombieFredrik, Claude: **DirtySpike, a new module (frame8's variant 42), a prototype**: a waveshaper
  for a sine, after the Make Noise DPO's Shape (Fredrik: nothing stock makes the spike; the name is his). Shape
  goes from the sine (0) through a thin spike (64) to a dirty triangle with a notch at each tip (127). In is taken
  four times (an oscillator's sine fills -1..1) as u; the spike is u q^15 with q = 1 - alpha (1 - u^2), alpha =
  (2 Shape)^2, so the sine narrows by degrees into u^31; past 64 the output is S + cc (T - 1.5 S), T a polynomial
  in u, u^3, u^7, u^15 within 0.04 of a triangle from a sine, cc = 2 Shape - 1: the spike's part goes through
  nothing at about 110 (the 5th harmonic's phase turns over, the level and brightness dip) and ends turned over in
  the triangle's tips. CV adds to Shape by CV amt, bipolar (an LFO's full swing at 127 sweeps the range); Shape
  and Level glide (5 ms). Memoryless but for the glides: 72 cycles on every way (no branch), 72 words of code, 11
  of X. Checked by `check_dirtyspike.py` in G1-Emu (9 cases): Shape 0 is the OscA's own sine at its own level
  (harmonics below -82 dB); the share of the sound in the 5th harmonic and up 0.000, 0.023, 0.200, 0.417, 0.551
  at 0, 16, 32, 48, 64, the spike at the sine's peak, its 3rd to 15th harmonics -1.3, -3.5, -6.8, -11.2, -16.8,
  -23.6, -31.7 dB against the 1st; 127 at 0.71 of the peak with six turning points a period; the 5th harmonic in
  phase at 64 and turned over at 127, the dip at 111; CV both ways, CV amt 0, Level, the glide, the demo patch.
  Also `check_morph.py` (`G1MODS_MORPH_ALL=1`, its patch: ok), `check_nme_data.py`, `check_panel_lights.py`,
  `check_panel_frames.py`, `check_web_bundle.py`. Not played on a real G1.

- [Tests] zombieFredrik, Claude: **`tests/check_live_add.py`**: every module of the registry added to a running patch
  with the messages NME sends (an empty patch, a NewModule each, then its parameters), against the same patch uploaded
  whole, by every program word of the chain and the last word the 68k wrote at each X/Y address; and the order NME had
  (a parameter before its module) must differ. From a patch built through NME's MCP bridge that played otherwise than
  uploaded whole: the recorded PC Port stream had 24 parameter changes ahead of their module's NewModule, which the OS
  drops; the OS side was right (a variant's subtype rides in its NewModule, its cables link live). The fix is NME's
  (`live-add`). NOTES.md, 'A patch built live'.
  All 48 modules, on the rack ROM and the 3.03b: 0 words differ live against whole; the old order differs in 7 to 1031
  words a patch. Patches that get no voice together are split until they play.
- [Tests] zombieFredrik, Claude: **`tests/check_panel_lights.py`**: every module's panel has the lights its OS type
  sends (`led=`, `steps=`, `bits=` in build.py against the panel's `led`, `meter`/`led-array` and `led-step`), since one
  missing shifts every LED after it in NME. 50 panels agree; on StrikeFold's panel before 80a2513 it fails. No emulator.
- [Fix] zombieFredrik, Claude: **StrikeFold's panel has its Strike LED.** The OS sends one (Strike's last value
  above 0) and NME's data names it, but the panel had no light, so NME counted one LED too few and every LED-bearing
  module after StrikeFold in a patch showed its neighbour's LED (Fredrik in the emulator: an AD-Env's LED blinking
  with nothing in its trigger). Found by comparing every module's OS LED/meter with its panel's lights; the rest agree.
- [Fix] zombieFredrik, Claude: **Lucy's Steps, Fill and Rot follow a morph together.** Each of the three
  knobs' routine writes what the three make together (Fill held at Steps, the count's start (Rot * Fill) mod
  Steps) and read the other two from the module's record at +5 of a parameter's eight bytes: the knob's own
  value, which a morph does not change. With two or three of them in a morph group each routine took the
  others' patch values (Steps 15 to 31 and Fill 16 to 32 by the morph left Fill's word at 16, by hand 32).
  They read +3 now, the value in use, which the OS keeps with the morph's included (and with a hand's, as
  before; measured in the bench's RAM). Found by `tests/check_morph.py`'s new `G1MODS_MORPH_ALL=1`: every
  parameter of every module in `modules/registry.json` (47 modules, 323 parameters, 16 patches, the bare
  frames left out), moved by the morph to 48 and to 127 and set by hand to what the law gives there,
  compared by the words the 68k writes to the DSPs (G1_HPTRACE, decoded with the kernel's host commands) and
  named by parameter with ten coded runs. Animatek's Mix1-1A is the one other module whose words differ
  (its On, below the morph's top; reported, not changed here).
- [PLL] zombieFredrik, Claude: **the PLL hears a band, not a low-pass.** On the lab image a TZFM hard-synced to an
  OscA (a wave above zero most of the cycle) left it with no edges at all: two low-passes kept the DC and lost the
  crossings. A third one-pole, and the edges on the second's less the third's: no DC, 12 dB an octave above. In
  the bench (an OscSlvE on its Mst, the note C4): a saw C4 locked in 34 ms; a TZFM with FM at 2:1 in 32 ms (178 ms
  at Rate 24); the synced TZFM at its sync's C#3 to 0.2 cent (it locked on the 4th harmonic with the band of two,
  and never with the low-passes); a Swarm, a detuned cluster with no single pitch, wanders about it (+0.7 semitone
  on average at Rate 24, +2.6 at 64). 84 -> 91 cycles, 12 X words. `check_pll.py`, `check_leds.py pll`,
  `check_morph.py` pass.
- [TZFM, PLL] zombieFredrik, Claude: **TZFM gets hard sync and nothing else; soft sync is a module of its own, the
  PLL** (Fredrik: the complex oscillator "on the best modular way": a PortamentoA between the MasterOsc and TZFM's
  Master already makes it follow late, a folder after it shapes it, so neither goes inside). The Lag and the
  off/hard/soft Sync of the commit before are taken out; TZFM keeps its five parameters and gains a Sync input: a
  rising edge there (below 0, then 0 or more) starts its cycle again, and with nothing plugged in nothing happens.
  Its words are now read in their order through `(r3)+` (no displaced reads, no tail): **60 cycles where it was 75**,
  Sync 7 of them. **PLL**, frame8's variant 41: an inner oscillator that chases the pitch of In and gives it out of
  Mst as a MasterOsc's Slv does (the master's increment, T = 4 f / 96000), so any slave oscillator, Clavia's or ours,
  follows it. At each rising edge of In (low-passed twice at a third of its own pitch, so a bright wave gives the
  fundamental's edges) its phase is the error, or -1/+1 when it wrapped no time or twice (a frequency detector: it
  finds the pitch from anywhere); the phase is pulled by g, the frequency by g^2/4 of itself, g = Rate + 4 CV.
  Rate 0 holds; an LED while locked. 84 cycles on an edge's sample, 11 X words, 68 of code (91, 12, 74 since: the entry above). Checked in G1-Emu:
  `check_tzfm.py` (the old cases without the cable, and with it 99.8 % of the power on the sync's harmonics),
  `check_pll.py` (an OscSlvE on it at an OscA's pitch within 0.1 cent, there in 33 ms at Rate 64 and 428 ms at 16;
  Rate 0 holds E4; a CV locks it at Rate 0; a fifth up; the OscA an octave up live; nothing in In: E4),
  `check_leds.py pll` (lit locked, dark unplugged), `check_morph.py` (the PLL's Rate and TZFM's Pitch by morph, rack
  and 3.03b), `check_frame8.py`, `check_nme_data.py` against NME's layer, `check_web_bundle.py`.
- [TZFM] zombieFredrik, Claude: **Lag and Sync (off, hard, soft) on TZFM, a complex oscillator's carrier** (a
  tester asked for a complex oscillator; branch `tzfm-complex`, a design that the next commit takes back to hard sync
  alone, kept here for its figures). Parameters 6 and 7 of the frame, after the five, which keep their places; a
  fourth input, Sync. Lag: a one-pole on the Master input's pitch in the log domain (Mitchell's: the octave from `clb`,
  linear inside it, back by `normf`), S kept in 48 bits so a slow lag never stalls, 1 ms at 1 to 1.45 s at 127, 12
  steps an octave; Sync: a rising edge multiplies the phase by 0 (hard) or 1/2 (soft, a pull that locks near a
  multiple). The X words are read in their order through `(r3)+` (no displaced reads, no tail): 75 -> 88 cycles,
  Lag 25 of them, Sync 9, the reads 21 fewer. Checked in G1-Emu: `check_tzfm.py` (the old cases, Lag 0 with the
  master, Lag 61 and 85 later by 85 ms and 400 ms, as late up as down; Sync Off/Hard/Soft: 0 %, 99.9 %, 99.5 % of the
  power on the sync's harmonics, Soft's strongest its second), `check_morph.py` with a TZFM case (Lag, Sync, Pitch;
  rack and 3.03b), `check_frame8.py`, `check_nme_data.py` against NME's layer. The demo at Lag 0 and Sync Off has
  the old pitch to the sample's period (the start moves by the longer load).
- [Fix] zombieFredrik, Claude: **A morph moves our modules' parameters, as it moves Clavia's.** Fredrik
  (G1-Emu's app, NME): Lucy's Fill in a morph group on Knob 1 did nothing; a Wave's parameter went to a wrong
  scale. A morphed parameter is sent by the OS's morph (`$1144C4`), which takes its law from the type's `+$10`,
  and ours had the donor's: ClkDiv's gave every parameter but the first a 0 at every position of the morph
  (and while a parameter was in a group, turning it did nothing either), the Mixer (3)'s gave its level
  curve's DSP words, which our routines took as values. Every type `control_type` and `audio_type` build
  (frames, their variants, aliases, types of their own: all of zombieFredrik's and Animatek's) now has a
  `+$10` of its own (`morph_law`: ten bytes a type and one shared routine) that answers the OS's plain law
  (`$115602`) with the parameter's own maximum, so the morph hands our routines plain values and they do
  the law as for the knob. Lucy's Steps/Fill/Rot routine found the module through the caller's `a4`,
  which the morph's own loops do not leave; it finds it from the request now (`$110666`, `$11067E`). New
  `tests/check_morph.py`: eight parameters (a Constant and an OscA of Clavia's; Slope's Level, frame8
  control; Lucy's Fill, frame16; Level's Amount, type 42; Wave's Pitch, a ratio law, and its Bank, frame8
  audio; the Scale Quantizer's Scale, a table) moved by the editor's morph value, by the patch's and by Knob
  1, each as with the value set by hand, back at its base when the morph is taken off, no 68k hang; on the
  rack ROM, on the 3.03b (`os =`) and on the 3.03b flashed through the Key's boot ROM. Before the fix (the
  same check on 302c80a, rack ROM: 16 wrong) the two of Clavia's followed and none of ours: Slope's Level,
  Lucy's Fill, Level's Amount and the Scale stayed at their base or 0, Wave's Pitch stopped (0-1 Hz for
  523) and its Bank went to another bank. `check_lucy.py`,
  `check_panel_frames.py` pass. The package grows by 1,032 bytes (`all`). NOTES.md, "Morphs on our types",
  also has an NME fault found on the way: taking a parameter out of a morph group sends nothing to the synth.

- [slope] zombieFredrik, Claude: **Slope, a new module (frame8's variant 40), a prototype**: a slope
  generator after Serge's slope generator and Buchla's 281, at control rate. In is followed at Rise's speed
  up and Fall's down (a slew); Trig starts a rise from where it is (Once: rise then fall; Hold: up while the
  gate is high; Cycle: again at each end, an LFO of 0.025 to 480 Hz); Both, 8 units an octave, shortens or
  lengthens both times; Out (0 to the logic high, times Level), EOR, EOC. Rise and Fall 1 ms x 20000^(v/127)
  (1 ms, 147 ms at 64, 20 s); Shape a rate that depends on the level, so the time is the same at any shape and
  a fall is its rise backwards (the middle of a rise at 0.889, 0.5 and 0.111 of the top at 0, 64, 127). The
  times are a table in the 68k (one word, a shift and a mantissa, so 20 s still moves), Shape's two words and
  Mode's three masks are written by their routines. 64 words, 14 of X, 69 cycles a tick (Both costs 4); the
  LED reads the value's own word through a new `above` threshold in `led_routine` (other LEDs' bytes
  unchanged). The code avoids `add y,b`/`sub y,a`: G1-Emu's JIT reads a 48-bit `y` (or `x`) stale when y0/y1
  was written earlier in the same block (jitdiff shows it on any such pair; the first draft stuck at one
  step in the bench), so v's two words go through an accumulator. Checked by `check_slope.py` in G1-Emu (18
  cases: times at 0, 64, 127, shapes, Once, Hold, Cycle, EOR/EOC tick by tick, slew, Both, Level), by
  `jitdiff` on its words (blocks of 1 to 32), and by `check_leds.py`, `check_nme_data.py`,
  `check_web_bundle.py`, `check_panel_frames.py`. The package grows by 1,010 bytes. Not played on a real G1.
- [cartesian] zombieFredrik, Claude: **the switches' routine reads the values in use** (the record's +3, not the knob's
  +5), as Lucy's does since 831d58e: a morph writes +3 only, so morphed switches or Off were not seen. check_cartesian OK.
- [cartesian] zombieFredrik, Claude: the panel's "Off" label is gone (Fredrik): Skip / Wait say it themselves.
- [cartesian] zombieFredrik, Claude: **Off: Skip or Wait, what a cell switched off does** (Fredrik). Skip (0, the
  default) is as before: a clock goes past an off cell. Wait (1): a clock lands on every cell in order, on or off;
  on an off cell Gate stays low (a rest) and Out holds the last cell that was on, while the cell (X, Y, the step
  LED) moves onto it; with every cell off it still walks, silent; Rst goes to the first cell, on or off, and the
  next clock plays it (a rest if off). The switches' 68k routine (now also Off's) writes every window whole in
  Wait and a new X word ON (bit c: cell c on); the DSP gives an off cell no gate and keeps VCELL, the cell Out
  plays. Dearest tick 175 -> 189 cycles, 186 words of code, X 116. Parameter 34 Off; the panel's Skip/Wait
  buttons with a label Off at the top. check_cartesian.py 75/75 (Wait: a path with cells off, XY and a path with
  Clk Y, X and Y against the model, the gate and Out against it, Rst onto an off first cell, every cell off, Off
  and On turned while it plays).
- [cartesian] zombieFredrik, Claude: **the cell switches are the step LEDs** (Fredrik: one control, not a switch and
  an LED): each On button lights red while its cell plays (NME's new `led-step` on a button, NME branch buttonled);
  the sixteen separate LEDs are gone.
- [cartesian] zombieFredrik, Claude: **One control, Path, instead of Mode and Path** (Fredrik in the emulator: two
  choices confused). Mode is gone; Path is 0 to 16: 0 is XY (Clk X along the row, Clk Y down the column), 1 to 16
  the sixteen paths in their order, walked by Clk X. Clk Y goes round the sixteen paths (after Rnd B, Rows) and
  never to XY; Rst comes back to Path's own path. Path writes two X words (the path and whether it is one) from a
  table, so the DSP code is the same: 175 cycles the dearest tick, as before. Parameters now 0-15 values, 16-31
  switches, 32 Path, 33 Range (Cartesian never shipped). The panel's Path selector starts with XY; the Mode
  buttons are gone. check_cartesian.py 48/48 (new: from Path 16 Clk Y goes round to Path 1, as the model).
- [cartesian] zombieFredrik, Claude: **One LED by each cell, and the modes named XY and Path** (Fredrik in the
  emulator: the row of sixteen LEDs under the grid did not say which cell; "Snake" was both a mode and a path).
  The panel has sixteen one-LED led-arrays, each showing its own step through NME's new `first` attribute
  (NME branch cartesian); the texts say XY mode and Path mode. Seen in the web designer.
- [cartesian] zombieFredrik, Claude: **Fix: the switches' 68k routine calls the OS's X writer at the target's
  address** (3.03b: $10D162), through `m68k()` as every hand-written routine, not the rack ROM's $10D142. In the
  3.03b image (R7, never flashed) the first switch value at patch load hung the 68k (`write16 000004 pc 10c29e`:
  $10D142 is inside another routine there, which writes through a null pointer). The module's own check runs on
  the rack 3.03 ROM, where the old address is right, so only the image gate saw it.
- [cartesian] zombieFredrik, Claude: **Cartesian, a new module (frame40's variant 4; 3 is retired), a Cartesian
  sequencer**: a grid of four by four values, each with a switch that skips its cell. Cartesian mode: Clk X
  along the row, Clk Y down the column, each wrapping; Snake mode: Clk X along one of sixteen paths (rows, rows
  back and forth, columns, spirals in, out and the other way, diagonals, zigzag, pairs, corners, a torus
  diagonal, every third, two scrambles; Path), Clk Y the next path from the same step (as the René's Snake has
  Y-CLK choose the coordinate set). Rst: the first cell that is on, at once, and the next clock plays it
  (Snake: Path's own path again). Out (the value times Range, as a unipolar knob's: not quantized), Gate (high
  while the clock that moved is high, from a move that found a cell), X and Y (column and row, a quarter of a
  logic high each); step LEDs carry the cell. Every move is one search: the switches' routine works out on the
  68k (`cartesian_access.s`, 108 bytes, assembled with m68k-elf-as) which steps of each path are on, a word a
  path, and the DSP turns that word to the step it is on and counts its leading zeros (`clb`); Cartesian mode
  searches Rows and Cols cut to the row or column. One event a tick (Rst, Clk Y, Clk X). 175 words, 115 of X,
  175 cycles on the dearest tick (215 in the first version; the edges walked with r2, the window turned as a
  doubled word). The package grows by 1,718 bytes (44,660). `check_cartesian.py` in G1-Emu (poisoned
  registers): a model of the module fitted to the cell after every edge in both modes, with switches off,
  Clk Y, Rst and both clocks on one edge (Y first; X first does not fit), the Gate against the model's at
  3,600 readings a run, each path's order with all cells on and with cells off, switches and a value turned
  while it plays, X and Y, Range, Out against a unipolar Constant, every cell off holding, the step LEDs, and
  the demo `cartesian.pch` (ClkGen, ClkDiv /5, Scale Quantizer, OscA, AD-Env): 46 of 46. Also `check_nme_data` (on
  the NME branch `cartesian`'s layer), `check_panel_frames` and `check_web_bundle` pass. Not played on a real G1.

## 2026-12-14

- [Monk] zombieFredrik, Claude: **Breath back to its two high resonators, three times stronger, no noise.**
  On the Key (R5, 2026-12-14) Fredrik found the noise version (3966369) "brusigare .. var nog bättre innan":
  that commit is reverted, and Breath's strike into the 4950 and 3802 Hz resonators is ×3 (`BREATH_GAIN`),
  the range he asked for on 2026-12-13. In the bench, Breath 127 against 0: +3.5 to +3.1 dB RMS (R5's
  noise +4.2 to +3.1), Breath 0 the same sample for sample. check_monk 17 of 17.
- [Docs] zombieFredrik, Claude: **every module of ours has now played on a real G1.** The `real_g1` notes went
  out of eleven `module.json` (Acid, Chip, Circles, CSaw, CZ, LPG, Swarm and Triple, played on the Key on
  2026-12-13 after their rewrite for cycles; Op4 and KnobCV the same evening; Lucy on R3 and R4 on
  2026-12-14); Lorenz's says it played on R3 and that Rho's glide has not yet. Animatek's fourteen were
  loaded and played on R4 on 2026-12-14 (by ear, CCOut's and NoteOut's MIDI not yet seen).
- [Circles] zombieFredrik, Claude: **its level sits with Clavia's oscillators; it no longer clips inside.** On
  the Key it was much louder than the other modules: in G1-Emu circles.pch's struck C4 peaked at -44.2 dBFS,
  which is full scale times Level, the resonators' sum clipped (22 dB over, by the level with the input
  turned down), against -54.1 for a stock OscA alone. And a two-pole's response to a strike is g / sin(w), so
  the level fell 6 dB an octave on top of the exciter's own (C4 to C6: 21 dB down). The input's gain, the
  level's share, now carries f0 / fs: (d^2 + 1/4) f0 / fs / 4 where it was (d^2 + 1/4) / 16. circles.pch's C4
  peaks at -55.8 (-53.7 at Level 127, OscA -54.1), C4 to C6 falls 9 dB; at its knobs nothing clips from C2
  (-49.1) up, Damping 0 -47.7. Three instructions more in stage 0 (183 to 186 cycles), the dearest sample
  still 191. A quieter exciter keeps less of its weakest partials (a partial whose g x is under the last bit
  does not build up), so drive.pch's Mixer goes from 20 to 36: at 20 the eighth partial sank under it at
  Brightness 64 where the law has it 6 dB under 127. The Brightness check's old 11 dB at 0, "not explained",
  was the clipping's: the eighth partial is now silent there, as its law says. `check_circles` gets the level
  against drive.pch's stock OscA (-1.3 dB; window -4 to +1) and passes (8 of 8, poisoned registers).
- [LPG] zombieFredrik, Claude: **Level glides, no zipper.** On the Key Level zippered: a knob step jumped the
  gate's amount, which the vactrol follows up in 2 ms and whose rise strikes the filter. The knob now writes
  X word 38, and word 18, the Level the code uses, moves 1/128 of the way to it in turn 0 (each fourth
  sample: 5 ms), as Lorenz's Rho. G1-Emu, a stock Constant at In, Level turned a step each 20 ms: the largest
  jump in a sample 0.00034 to 0.000045 (40-70, Ring 48; -17 dB), 0.00069 to 0.00010 (Ring 127), 0.00062 to
  0.000015 (90-120; -32 dB), at the bench's +36 dB. Six instructions in turn 0, the one with room (87 to 96
  cycles): the dearest sample stays 96. Its level is not changed: fully open it passes In at the level it
  came in (a stock OscA's sine -54.3 dBFS through it, -54.1 alone; a saw's RMS -58.6 against -59.0, its peak
  +5.6 dB from the filter's ringing at Ring 48); the demo is lower (-65.9) because its Ping opens it half
  way. `check_lpg` gets the glide (largest jump under 0.00015) and passes (7 of 7, poisoned registers).
- [Fix] zombieFredrik, Claude: **Rotary: Horn, Drum and Tremolo glide, and Accel, Doppler and Tremolo get laws
  that use their travel.** On the Key (2026-12-13) it zippered a little and its knobs were hard: set fast with
  Doppler and Tremolo both at 127 to sound like a Leslie, at the defaults it did too little. The three levels
  were worked out once a round and taken at once; each now moves 1/32 of the way a round (2.7 ms) to what its
  job works out, so a knob step is a ramp: the largest sample-to-sample jump from a one-step turn (G1-Emu, A/B
  against no turn, the session's settings, fast, 127) goes from -44 to -65 dB re peak for Drum, -61 to -78
  for Horn and -57 to -75 for Tremolo with a 104 Hz sine; -47..-50 to -66..-68 dB (second difference) with
  987 Hz. Rate, Accel and Doppler did not step (Doppler's delay already followed its goal). The laws, in
  tables (the 68k looks the knob up): **Accel** was linear in rate (3.4 s at 0, 0.6 s at 32, 0.2 s at 127:
  three quarters of the travel within half a second), now the time halves each 32 steps (1.49 s at 0, 0.37 s
  at 64 as before, 0.095 s at 127; the drum four times each). **Doppler** goes by the root of the knob, the
  same most at 127 (the line's 64 samples allow no more): 32 gives half of 127, the old 50 is about 20.
  **Tremolo** is the same dB a step, to 20 dB at 127 (it was 14), 10 dB at 64 (4.4); the old 127 is about
  89; the drum's is 0.53 of the horn's in dB (10.6 at 127; it was 0.53 of the depth, 4.7 dB). Felucca's
  depths are now Doppler about 20 and Tremolo about 28. The parameters and their order are as they were.
  161 cycles as before (the glides sit in the three cheapest jobs; the drum's cosine job two cycles cheaper
  for it), 275 words of code (261), X 41 words (39). `check_rotary` passes (17 of 17, poisoned registers):
  Tremolo's and Doppler's expected figures by the new laws, two cases more for Accel at 0 and 127.

- [Fix] zombieFredrik, Claude: **Monk's Breath is a breath that follows the vowel, and has range.** On the
  Key Breath did very little: it was two fixed high resonators struck with the voice. Now Breath also adds a
  noise (a multiplicative generator, x * $0343fd, as Snare8's) to the strike, by the knob, up to +-1/8, so
  all five resonators ring with it: the three formants shape it by the vowel, the two high ones hiss. What
  Breath adds against the voice alone (G1-Emu, Pitch 64, the runs aligned and subtracted), at Breath 127 for
  oo, oh, ah, eh, ee: before -8.9, -7.6, -10.3, -2.6, -10.8 dB; now +2.3, +3.6, +0.8, +8.5, +0.4 dB. At 64:
  before -14.8 to -16.7 (eh -8.5), now -2.9 to -6.1 (eh +2.1); about 11 dB more at every place. Breath 0 is
  as before, sample for sample (G1-Emu, Vowel 0 and 96 against the build before). Cheaper too: the formants' reads
  and writes moved into the parallel moves of the instructions beside them (ten cycles), which pays for the
  noise: 130 cycles (134), 260 words of code (264), X 58 words (55). `check_monk` passes (17 of 17, poisoned
  registers): the harmonic cases with Breath 0, and new ones for the noise, by a comb (a sample less the
  one a period before leaves only the noise): at Breath 127 +1.5, -0.4, -1.8 dB against the voice at oo,
  ah, ee; at 64 6.5 dB under that (the high resonators' part goes by the square, their strike and the
  noise both following the knob); 22 dB louder at 600 Hz for oo than for ee, 9 dB louder at 2950 Hz for ee; a
  hiss at 4950 Hz (+6 dB against 6500 Hz).

- [Modules] zombieFredrik, Claude: **Hat9: three bits a sample in Y, the open hat at 16 kHz with a loop.** On the Key
  (909 bank) "could have better samples". Measured against the TR-909 ROM the bank was made of: the source was not
  the limit, the coding was. Two bits a sample gave 9.5 dB signal to coding noise and clipped the strike (crest
  factor 6.5 dB where the ROM's is 9.7); the open hat's 12 kHz folded its top over (2.1 dB from the ROM's spectrum
  for the closed hat at 16 kHz, 4.1 for the open one at 12). Neither a low-pass before thinning (closed 2.7 dB:
  the pulses give back what folds over) nor ADPCM (the hats are near white at these rates: under 1 dB of
  prediction gain) helped. Now: the bank is the module's Y data (X 1,126 words -> 46, Y 0 -> 1,246; Clavia's
  modules use little Y, so Hat9 now fits beside a Wave or a Speak), its bits are the bank's (`bits`: 2, 3 or 4;
  `make_bank.py` makes 3: 14.5 dB, crest 9.4 dB), both hats at 16 kHz, and the open one keeps its first 0.4 s and
  plays the last 0.2 s of those again and again under its levels to 0.77 s (its tone is steady after its first
  50 ms: centroid 8.0 +- 0.4 kHz). 909 bank in G1-Emu: closed 2.0 dB from the ROM, open 2.0 (was 4.1); peak
  -18.8 dBFS (was -21.5), RMS of the first 100 ms -28.4 (-28.7) closed, -31.6 (-33.3) open. The bank's gain is
  in its levels (the `asr` is gone), so any bits play as loud as two. 97 cycles (was 98: the strike, T's dearest
  way, is written last and falls into the end); flash +764 bytes. A bank of before (two bits, no loop) builds
  and plays as it did: `check_hat9` passes with it and the old peaks (0.0870, 0.0801). The same command makes
  the new coding (`make_bank.py out.json --raw r909hh.bin 32000 --closed-at 24576:6144 --open-at 0:24576`);
  the old one is `--bits 2 --open-rate 12000 --open-keep 0`. This repository's bank is now made by
  `own_hats.py` (Hat8's recipe in floating point at 96 kHz, Tone 112: the old one was Hat8 recorded at Tone 80,
  a centroid of 2.9 kHz). NME's memory figures for Hat9 corrected (X 3.2 %, Y 86.6 %; they said X 0.25 %).
  `check_hat9` passes with the shipped, the 909 (local) and the old banks, poisoned registers.
- [Op4] zombieFredrik, Claude: **five sounds with the module, and as presets in NME.** On the Key (2026-12-13)
  Fredrik found Op4's 40 knobs hard to handle: "it must have some presets". The four patches made on the spot
  then (`op4-brass`, `op4-bell`, `op4-bass`, `op4-drawbars`) come with the module now, beside the demo's
  electric piano, each with its line on the site (`patch_notes`). A module.json may name some of its patches as
  `presets` (patch -> name): `tools/make_nme_data.py` reads the module's values out of each (its one instance,
  a variant's by its subtype) and writes them into its NME entry as `<preset name values>`, which NME (branch
  r5-panel) offers as the type's factory presets in the Inspector; recalling one sets the knobs through NME's
  usual parameter changes, one undo step. The patch stays the one source. `check_nme_data` checks every preset
  against its module's parameters (count and ranges). No DSP or parameter change.
- [Triple] zombieFredrik, Claude: **the intervals in a display, named at a whole semitone.** Fredrik on the Key:
  a hint when the two other voices sit on real note steps. Int2 and Int3 have a display each beside their
  knob (`fmtTripleInterval`, new in NME): "+7 5th", "-12 Oct", "0 Uni" on a whole semitone, a bare number for
  the detunes and quarter tones between ("+0.03", "+7.03"), worked out from the module's own table of 65
  intervals and the half step between two (as triple.asm does). NME keeps a copy of that table;
  `check_nme_data` checks it is the module's. The bottom row moved to make room (jack, knob, display, twice).
- [Wave] zombieFredrik, Claude: **the Position CV's amount knob has a label, PosMod.** Fredrik on the Key asked
  what the unlabelled knob was.
- [Fold, StrikeFold] zombieFredrik, Claude: **as loud as Clavia's oscillators, and no tick when Fold or Symm is
  turned** (both heard on the Key: "level high", a tick a knob step). *Level:* Out's routine is now value *
  2^21 / 110 (mulu, no DSP cost), so at 110, the default, the fold's full swing goes out at a quarter, as an
  OscA's does. G1-Emu, note 60, the same 2Output at 127: an OscA's sine peaks at -18.1 dBFS (RMS -21.2); a
  default Fold (Fold 40, Symm 0, Out 110) peaked at -7.4 (RMS -9.4) and now at -18.1 (RMS -20.2); a struck
  StrikeFold at Out 127 -6.2, now -16.9 (-18.1 at Out 110). Every patch with them is 10.7 dB quieter, nothing
  else changes. *Glide:* Fold, Symm and Out each write a knob word, and the word the code uses moves 1/512 of
  the way to it each sample (5 ms at 96 kHz, as Lorenz's Rho). With a Constant at In (the output at rest), a
  step every 20 ms, at the old level: Fold's largest sample-to-sample jump 0.0187 -> 0.00004 (Fold 40-60),
  Symm's 0.0021 -> 0.00001; StrikeFold's Fold 0.0307 -> 0.00006, Symm 0.0016 -> 0.00001; Out on a slow
  sine 0.00036 -> 0.00003 (the wave's own step). *Cycles:* the X words laid out in the order the code meets
  them (r3 walks through them, most reads in parallel moves), the clamps of f, t and g to 1 done by the
  data ALU's limiter in place of compares and branches, and the tails without the add: Fold 95 -> 89,
  StrikeFold 162 -> 139, with the three glides. StrikeFold's LED reads X word 0 (Strike's last value, as
  before). `check_fold` gains Level (a default Fold against the OscA, within 0.5 dB) and Glide, and
  `check_strikefold` Glide; its absolute levels are scaled by the new Out.

- [Docs] zombieFredrik, Claude: `EVALUATE.md` rewritten for `next`: the three folders and their branches, the
  suite and what it prints, the OS build with no switches, and where the hardware stands. Its commands run
  in a fresh clone of the three. The lab text of 2026-12-08 is gone; its branches are history.

- [Fix] zombieFredrik, Claude: `tests/check_leds.py` read Clavia's theme from `../NME-025`, our own folder's
  name, so it failed in the usual three folders (`../Nomad2026`, as `check_nme_data.py` has it). Found by
  running the suite in a fresh checkout of the three.

- [Build] zombieFredrik, Claude: **the branch builds what the Key runs with no switches.** The package's border
  (`$326000`) and Lorenz are in (their condition of 2026-12-12, room in the package, was met by the shared
  parameter routines), and the two switches every Key image since R1 was built with are now the defaults: the
  shared parameter routines (`G1MODS_PARAMS=own` gives every type routines of its own, as before) and the type
  table at the top of the free RAM (`G1MODS_TABLE=below` puts it below the panel's variations, as before in a
  build with them). `patch_rom.py all+panel` with the label, the local banks and `G1MODS_READ_DIAG=1` is the
  R image. PORTING and NOTES say so.

- [Fix] zombieFredrik, Claude: **Lorenz's Rho glides, no zipper.** On the Key Rho zippered: Z is put out about
  its centre, rho - 1, and a knob step moved that centre at once, a step in Z each step (G1-Emu: Rho 30 to 40
  a step each 20 ms on a resting Lorenz, Z jumped 0.006 in a sample; X moves smoothly, its state being
  continuous). The knob now writes X word 16, and word 8, the rho the code uses, moves 1/512 of the way to it
  each sample (5 ms at 96 kHz): the largest jump is 0.00005 (41 dB less). Six instructions more, X 17 words.
  `check_lorenz` passes (11 of 11, poisoned registers).
- [Docs] zombieFredrik, Claude: KnobCV's module.json gets its `controls`, `inputs` and `outputs` texts (the only
  module of ours without them, so its page showed the knobs and jacks bare), and its `real_g1` mark: played
  on the Key on 2026-12-13, and `lucy-talks` on R3 on 2026-12-14.

- [Docs] zombieFredrik, Claude: NOTES.md's register rule brought up to the sample interrupt: it said r1, r2 and
  r5 were free; control-rate code may name only r2-r5 of the address registers (what the interrupt saves),
  audio-rate code may use r1, and the builder refuses the rest.

- [Fix] zombieFredrik, Claude: **the bounded read writes its host commands with the 68k's interrupts off,
  each waited on until the DSP has taken it.** On the Key R3's display said a read on DSP0 gave up with CVR
  $47 and ISR $06 (once, the sound unharmed): the command in CVR was someone else's, taken, and no answer
  came. The OS's tick interrupt ($1008A4 in the 3.03b) sends $C7 to every DSP through $10C2F6, which writes
  CVR without waiting for HC; landing between our $BB and the DSP taking it, it replaced the read. Clavia's
  own read has the same race and would wait for ever. `tools/readx.s`: `ori #$0700,sr` from the address to
  the second command, a bounded wait for HC to clear after $BF and after $BB (256 turns; a DSP that takes
  neither is a give-up, as before), then the mask back and the wait for the answer as before. The main loop
  runs in supervisor mode (the OS lowers its mask with `move #$2000,sr`).

- [Fix] zombieFredrik, Claude: **Lucy jumped by r1, which the sample interrupt does not save: the dead DSP on
  the Key.** Control-rate code runs at the main level, and Clavia's sample-interrupt handler saves only x, y, a,
  b and r2-r5 (the docs session's finding, from the handler's first words; on Clavia's own OS half the sample
  interrupts come back with r1 changed). Lucy's two jumps (`move x1,r1` / `bra r1`, and Wave's) and its place
  store went through r1: an interrupt between the move and the branch sent the DSP off with an audio module's
  r1, a dead DSP until power (the Key, R1, Speak with eight Lucy on a ClkGen, lucy-talks; "the Lucys behave
  strangely" where it landed inside itself). The jumps now go by r2, which every turn loads afresh, the shapes
  read their words by r3, and the place is stored by r3 (`x:(r3+$24)`, `x:(r3+$25)`). And **`control_type`
  refuses control-rate code that names r0, r1, r6, r7 or an n or m register**: checked by building the old Lucy
  (refused). Of the 17 control types only Lucy named one; 16 audio types use r1, which is theirs inside the
  interrupt, as in Clavia's. G1-Emu (the docs session's `G1_R1CHECK` and `G1_CYCLE_STRETCH`, local): Speak with
  eight Lucy at 20 % dearer instructions goes silent on the old build and plays on the new one; nine Lucy with
  Speak comes back at a `bra r1` 3 times on the old, 0 on the new. `check_lucy` passes under poison and
  `G1_HANGCHECK`.

## 2026-12-13

- [room] zombieFredrik, Claude: **the package's border moved: 86,016 bytes for it instead of 65,536.** The
  package now lies in the flash from `$326000`, right above the packed OS (which ends near `$3238C0`), where
  it lay in a sector of its own at `$330000`; the data left in the flash start at `$33B000` (was `$340000`),
  20 KB more for them. No sector boundary is needed (the update erases sectors 0-5 whole and writes one
  stream; nothing writes them at run time); only `tools/g1rom.py`'s three constants change. With the shared
  parameter routines (`G1MODS_PARAMS=shared`, still off) this is PORTING's step 3. NOTES.md, "The package's
  border". Checked in G1-Emu with `G1_REGPOISON=a5a5a5a5` and `G1_HANGCHECK=1`: the whole suite (56 of 56)
  with 22,528 bytes of zeros put first in the package, so that the modules' code runs past 64 KB into it
  (82,590 bytes); again without them (56 of 56); and with `G1MODS_PARAMS=shared` as well (the package
  41,372 bytes of 86,016: 56 of 56 with the change to `check_erase` below). Not on a real G1 yet.
- [tests] zombieFredrik, Claude: `check_erase` takes a run that a bench with `G1_HANGCHECK` ends (a `HANG`
  line, no recording) as the OS stopping: for the store as Clavia has it that is the fault showing (with
  `G1MODS_PARAMS=shared` the Intel's case 12 s after the store jumps through a parameter table read as the
  chip's status, as the docstring said it would), for the erase that waits a failure. It crashed on the
  missing recording. Checked with and without shared, both under `G1_REGPOISON` and `G1_HANGCHECK`.
- [Build] zombieFredrik, Claude: **a DSP that stopped answering is left alone for a while, and a diagnostic build
  says which.** On the Key (R1) a DSP dies a moment after certain patches start (Speak with eight Lucy on a
  ClkGen; the cause is not known, and G1-Emu plays them all); the bounded read kept the Key up, but every read of
  the dead DSP waited its whole bound again, and with nine Lucy LEDs on it the main loop crawled and MIDI died.
  `read_x_bounded` is now `tools/readx.s`, assembled (GNU as, `readx.m68k`), in place of the hand-assembled
  bytes: the same read, and a DSP that gave up is marked with the tick, its reads answered from the cache at
  once and the DSP asked again after 250 ms; an answer clears the mark. It keeps every register but d0.
  `G1MODS_READ_DIAG=1` builds `readx_diag.m68k` (`DIAG=1`): a read that gives up prints, the first time and
  every 16th, `DSPn dead <caller>` and `X<address> C<CVR> I<ISR> <give-ups>`, the host port's CVR saying
  whether the DSP took the host command at all ($BB: never taken; $3B: taken, no answer). Seen in G1-Emu with
  the bench's lost host commands limited to the package (`lucy-talks`, poison, `G1_HANGCHECK`): the patch plays,
  no HANG, and the diagnostic build's display reads `DSP0 dead 1D36CA` / `X031F C3B I06 11`. `check_knobcv`,
  `check_note_out`, `check_ctrl_send` and `check_leds` pass.

- [Build] zombieFredrik, Claude: **our reads of a DSP give up instead of stopping the synth.** The OS reads a DSP's
  X word (`$10C32E`, `$10C34E` in the 3.03b) by writing the address and two host commands and waiting for the
  answer with no way out, so a DSP that does not answer stops the main loop: panel, MIDI and editor together
  (what the Key showed on 2026-12-13, image 68, on `lucy-talks` right after its voices went 1 -> 2 -> 1; the
  cause is not known). Every call of it in the package, the three polls' and our LEDs', meters' and steps' value
  routines, 23 in `all`, now goes to `read_x_bounded` (finish): the same read, the DSP number checked (0-3), an
  answer left from a read that gave up taken away first, and `$2000` turns of the wait at most. Each answer is
  kept by DSP and address (64 entries); one that does not come gives the last one, so a poll sees no change
  and a module goes quiet where the synth would have stopped. Clavia's own reads are untouched.
  `G1MODS_READ_WAITS=1` leaves the OS's read. Shown in G1-Emu with the bench's lost host commands
  (`G1_HOSTRACE=lose`, limited to a range of 68k PCs; local): with the OS's read, one command lost from it
  and the 68k waits for good at `$10C35C`; with ours, 404 lost from it on `lucy-talks` and the main loop goes
  on to the end of the run, the patch playing. `check_knobcv`, `check_note_out`, `check_ctrl_send` and
  `check_leds` pass under `G1_REGPOISON` and `G1_HANGCHECK`.

- [Build] zombieFredrik, Claude: **the main loop's polls at most once a millisecond.** Note Out's, CtrlSend's and
  KnobCV's polls chain on the main loop's first call and each took about 300 instructions every turn, where the
  OS's own idle turn is about 270: in G1-Emu, with `both.pch` playing and none of the three in the patch, the
  loop made 2,943 turns a second against 12,806 without them. A gate in front of the chain (`_poll_gate`, ten
  instructions) reads the tick the OS's timer interrupt counts at 4,096 Hz (`$1C57E0`, `$1C5800` in the 3.03b,
  checked against the interrupt's own read) and runs the chain only when four ticks have passed, else goes
  straight to the OS's call: 9,146 turns a second, the longest gap 0.42 ms. The modules' own code is untouched;
  Note Out loses nothing (its DSP counts the gate's edges), a module put in a patch is found within about
  128 ms instead of 43. `G1MODS_POLL_EVERY_TURN=1` leaves the gate out. Checked under `G1_REGPOISON` and
  `G1_HANGCHECK`: `check_knobcv`, `check_note_out` (live Chan and Mute too) and `check_ctrl_send` pass.
- [tests] zombieFredrik, Claude: `check_strikefold`'s Fold 19 and 38 take the two recordings' zero crossings as equal
  within the one at the window's edge: they start at different phases of the wave, and the main loop's gate
  moved that phase (174 and 175 with it, 174 and 174 without). A fold adds hundreds (524 at Fold 100).

- [Build] zombieFredrik, Claude: **the start message says which build it is: `G1MODS_LABEL=<text>`** (off unless
  asked for; Fredrik's wish, to see which image a G1 has). The version line reads "V3.03 G1-Mods 68" where it
  read "V3.03", from the first screen on and under the synth's name after it: the OS writes that line with
  `sprintf(buffer, "V%d.%02d", 3, 3)` into 18 bytes of its frame, and the format is pointed at one of ours in
  the package. 16 characters: a label of three to six gets "G1Mods" or "G1M". A G1 with the expansion keeps
  "V3.03 EXPANDED". Seen in G1-Emu with `G1_BOOTLOG` (registers poisoned, `G1_HANGCHECK`): the line from
  1.7 s on, IAm after.
- [Build] zombieFredrik, Claude: **the start message says which image it is: `G1MODS_LABEL=<text>`** (off unless
  asked for; Fredrik's wish, to see which image a G1 has). The version line reads "G1-Mods R1" where it read
  "V3.03", from the first screen on and under the synth's name after it: the OS writes that line with
  `sprintf(buffer, "V%d.%02d", 3, 3)` into 18 bytes of its frame, and the format is pointed at our text in the
  package, which has no conversions. Up to 8 characters of label. Proposed, to be agreed with Javier: one counter
  `R1`, `R2`, ... for every image built for a G1 (the images flashed before it keep their build numbers in the
  history). The base OS, always the 3.03b, is in the maintainer's notes, and the
  OS's version stays what its IAm and menus say. A G1 with the expansion keeps "V3.03 EXPANDED". Seen in G1-Emu
  with `G1_BOOTLOG` (registers poisoned, `G1_HANGCHECK`).
- [frames] zombieFredrik, Claude: **the hang at a quick restart, found and fixed.** The frames' `scan` took
  the slot as a whole word, where Clavia's OS only defines its low byte: the settings loader (`$12875C` in
  the 3.03b) counts the slots in a register started with `clr.b` that nothing else sets, so the word's high
  byte is what the reset left there, and a 68331's reset does not clear D0-D7 (after a quick power cycle they
  hold remains). With a high byte that was not 0 the scan read the slot's pointer tables at `$600000` and up,
  where no chip select answers, and with the boot ROM's bus monitor off a real G1's CPU stops for good. The
  scan now takes the low byte and returns at once for a slot past D (`hook42` goes through it too). Shown in
  G1-Emu with registers started at `$A5A5A5A5` (`G1_REGPOISON`) and a run ended at an access no chip select
  answers (`G1_HANGCHECK`), both local bench additions: without the fix a patch's boot hangs (exit 3), with it
  the whole suite passes under both (56 of 56). On a Nord Modular Key: an image with every module and the
  fix (room as it was on 2026-12-12 morning, `all+panel`) went through ten to twenty quick restarts and many
  more with other patches chosen between them, without a hang, where the image without the fix hung at the
  third.

## 2026-12-12

- [lorenz] zombieFredrik, Claude: **Lorenz, a new module (frame8's variant 39), a prototype**: the Lorenz
  attractor at audio rate, X, Y and Z out, In added to X's change; Rate (16 octaves, 8 steps an octave:
  a loop every 45 s at 0, about 1,300 a second at 127), Rho, Sigma, Level; an LED lit on X's positive
  wing. One Euler step a sample; the states in two words each and the time step as a mantissa and a
  shift (Rate's routine writes both words), so the slowest rate still moves them. 62 words, 16 of X, 71
  cycles a sample (104 before its words were laid out in the order the code reads them). Checked by
  `check_lorenz.py` in G1-Emu: chaos at Rate 127 (621 changes of wing in a second, at uneven times), each
  octave of Rate half the loops (1302, 646, 321), Rate 0 still moving, Rho 15 at rest on the wing's
  centre within 1 % of sqrt(beta (rho - 1)), Rho 0 at 0, the most of Rho and Sigma inside the word,
  Level in proportion, Z about its centre; and by `check_leds.py`. The package grows by 1,020 bytes
  (61,070 of 65,536). Not played on a real G1.

- [panels] zombieFredrik, Claude: **our panels laid out by the house rules** (Clavia's conventions, in the
  maintainer's notes, `nme-panels.md`): all of ours but Level, Bits, 8Counter, Divider and Op4. Animatek's
  modules are untouched here; the same rules for them are a proposal of their own (branch
  `animatek-panels`). Oscillators as CSaw and Chip (Pitch's value in a display beside its big knob, shown
  as 0 at the master's with `value-64`; Fine with its reset dot; CV pairs on the bottom row); counts as a
  display with ◀▶ (Byte's three, KnobCV's Knob, ChipArp's none: its Steps and Oct are buttons); modes as
  rows of buttons, Clavia's icons where one fits (CZ's waves and window, Organ's Perc, Raw|Cln,
  Loop|Data|Xor stacked, Stop|Slow|Fast); no describing text; labels clear of the names. Heights: CZ 6,
  Organ 7, ChipArp, TZFM, Swarm, Triple, Monk, Trio, Wave and Circles 5, Lucy 6 (was 7). Laid out with
  the maintainer's panel kit; looked at in NME's snapshot mode beside Clavia's panels; `check_nme_data`
  and `check_web_bundle` pass.
- [LEDs] zombieFredrik, Claude: **twelve of our modules light an LED, and an audio type can have one.**
  Lucy's output (by Out, as an LFO's), Organ's gate, the six drums', Speak's and StrikeFold's Trig, LPG's
  ping (beside the jack, as the ADSR's and the DrumSynth's), each from an X word it already had: no DSP
  code changed. `audio_type` takes `led=` as `control_type` does; an audio type registers it with
  `$116874` and part 0, as the EqMid does (`$116832` fixes the part at 1, and an audio type polled with its
  control records read nothing), and its value routine finds the X words at the first record's `+4` plus
  the second's `+6`. Lit now means above 0, as a logic signal is high (an LFO's low half lit a gate LED
  with "not 0"; FlipFlop's, the one LED before these, is 0 or high and lights as before), and the DSP
  number is pushed clean (`moveq #0,d0` first: the address's high byte came along). NOTES.md, "An audio
  type's LED". Checked by the new `tests/check_leds.py`: each module's own LED, numbered as NME numbers
  them, lit with a note and never without one (or, where the patch clocks the module, seen both);
  FlipFlop's too. Op4 has none yet: its gate word stays 0 where its LED would read it.

- [Fold, StrikeFold] zombieFredrik, Claude: **a Mode parameter, Fold or Wrap.** Wrapped, what passes the
  top comes back from the bottom ((y + 1) mod 2 - 1, the accumulator's low 24 bits), its jumps left sharp:
  the G1's WaveWrap folds, so this is the only wrap in it. The library (`lib/foldcore.asm`) has a second
  entry, `wrap_core`, ending in the same DC blocker; Mode 0, every old patch, is the fold as before. Cost:
  the test and branch that pick the way are on the fold's way too, so Fold is 95 cycles (was 88),
  StrikeFold 162 (was 155). `g1rom.cycles` counts a library from the entry a jsr names to its `rts`
  (every other module's count is unchanged, compared one by one). Panels after the house rules: Mode as
  two buttons (Clavia's triangle and saw icons), and NME's new `fold-display` (escape-frames): a sine
  through the module as Fold, Symm and Mode set it. Checked in G1-Emu: `check_fold.py` and
  `check_strikefold.py` gain wrap cases (jumps where folded has none, no DC, at Fold 0 the clean sine
  3.3 dB below the folded one, whose rounded tips are 1.5 steep at the middle), and `check_insert`,
  `check_nme_data`, `check_panel_frames`, `check_web_bundle` pass.

- [Fold] zombieFredrik, Claude: **its text no longer says the G1's WaveWrap does not fold: it does.**
  Measured in G1-Emu: a sine through WaveWrap has no jumps, and its turning points a period go 2, 19, 36
  as Wrap goes 0, 64, 127, at a steady peak: a triangle fold with sharp tips. Fold's text now says what
  it adds (Symm, rounded tips, a DC blocker).

- [NME] zombieFredrik, Claude: **Chip, CSaw and Fold laid out as Clavia's own panels.** Chip and CSaw as
  the slave oscillators (OscSlvA, OscA): Mst at the left, Pitch's value in a display beside a big knob,
  Fine with its reset dot, each CV input beside the knob it moves (CSaw's two on a bottom row, as OscA's
  modulation row), Out at the right edge; Chip's eight waves as a row of buttons at the top right,
  grouped NES · GB and SID, where they were a knob; each with its icon (Clavia's pulse, noise and
  triangle; a stepped wave and the SID's two combined waves drawn new in NME, escape-frames). Fold as WaveWrap: the CV and its amount, the big
  Fold knob, Symm and Level, In -> Out at the right. Pitch and Fine show -64..63 (value-64, as Clavia's
  Detune). Chip is 5 rows (was 4), CSaw 5 (4), Fold 3 (4). Panels only: parameters, ports and patches
  are as they were. Checked: NME draws them (pictures in its snapshot mode, beside OscSlvA, OscA and
  WaveWrap); check_nme_data.py.

- [Web] zombieFredrik, Claude: **the panel designer draws buttons as NME does.** A radio set (a button that
  does not cycle) is one cell a value, from 0 to its highest index, in a row when landscape, its text
  shrunk to fit as NME shrinks it; an increment pair shows its arrows (◀ ▶ landscape, ▲ value ▼
  portrait, with a state's own name when it has one). It drew a radio row as one box with its first
  name and a stepper as an empty box. Labels and button texts at about NME's sizes. Drawing only: the
  XML out is unchanged. Checked in Chrome: all 48 templates open and give back their XML, and a Lucy
  layout with a radio row, a named stepper and four display-and-arrows steppers looks as NME draws it.

- [CSaw] zombieFredrik, Claude: **the notch is 3 samples at Width 0 every time, where it was now and then 4.**
  The notch test took e = u + 1 with the 1 stored as $7FFFFF, one step short of 1, so when the phase
  landed exactly on -1 the fourth sample was still inside the notch (found by the docs check: one
  period in 131 held 4). The word is now -1 and the code subtracts it, so u + 1 is exact; the distance
  before the wrap, 1 - u, is worked out the same way. The code before 2026-12-11 had the same off-by-one
  and missed it only because its phase never landed on -1 in the test's second. 132 cycles on the
  dearest sample (131 before), 159 words. Checked: `check_csaw.py` all OK; 25 s at C4 held 4 once
  before the fix (the branches taken in that period were the ones -1 gives) and never after, 25 s at
  D#4 never either way.

## 2026-12-11

- [Tests] zombieFredrik, Claude: **`tests/run_all.py` sets `G1_BOOTMS=4000` unless it is set.** Most
  checks build a whole ROM with the OS packed, which needs about 2.5 s to unpack before it answers the
  handshake, and g1patchtest waits 1.5 s for a ROM; without it about forty checks failed at the
  handshake for anyone who did not know to set it. Checked: the suite at `room` 19173d5 with
  `G1_BOOTMS` unset failed 43 checks at the handshake; with 6,000, 53 of 55 passed (a CSaw check and
  NME's data behind a newer commit, neither from the wait).

- [Lucy] zombieFredrik, Claude: **A lane at 88 cycles on its dearest tick where it was 170** (102 told the
  OS, about 3 % of a DSP; it was 196, 6 %): four lanes cost about what the four-channel Lucy did. Fredrik:
  "sure .. kör". Half of a lane was the clock's edges and guess, done every tick; now every tick only counts
  the ticks Clk has been high and notes whether Rst has (a word each, which a turn takes), and writes the
  output, and the work is eight turns, one a tick: the clock, a start, the place, the step, the pattern, the
  dice, the chaos, the shape. A lane moves 3,000 times a second (it was 8,000): an edge is within 333
  microseconds of where it should be, and lanes on one clock in one patch are in step. **The pulse's
  phase is kept:** the clock's turn sees a pulse up to a round late, so it starts the guess at the ticks
  Clk has been high (a pulse is wider than a round) and trims it by where it had come at the edge; without
  that x48's steps were 10.0 to 11.0 ms apart, with it 10.33 to 10.67 (10.42). Loop's routine works out a
  round's first dice and chaos on the 68k; Prob's compare is in the chaos's turn. `check_lucy.py`, sixteen
  checks, OK at the tolerances it had; `lucy-chaos.pch` plays the same notes; `lucy-talks.pch` loads and
  plays. Not on a real G1.

- [Web] zombieFredrik, Claude: **the "played on a real G1" marks are back** (Javier asked: while the
  hang at start-up on the Key is not found, they are what helps most someone about to flash a real
  G1). His `real_g1` in a `module.json` again, now a text of why a module has not played on a real G1
  as it is: Op4, Lucy and KnobCV were never on one; the Acid filter, Triple, Circles, CZ, LPG, Swarm,
  CSaw and Chip played on the Key before today's rewrites for cycles. The overview's count (37/48),
  a pill on the card and the page, a "Real G1" row in the data sheet, and the risk notice says the
  count and the hang. Spanish strings for all of it. **[Docs] PORTING.md: how many more modules, and
  in what order** (Javier's: room on a real G1, then the shared routines, then the border at
  $330000). Checked: the bundle built (48 modules, 11 marked), the page looked at in a browser.

- [NME data] zombieFredrik, Claude: **the long names end "(G1-Mods)" again**, as Animatek's own modules'
  do, where the 34 by zombieFredrik ended "(G1M-zF)" (Javier asked for clean names, the author on the
  module's page and the site, which have it). Their `nme-modules.xml` only. Checked: `tests/check_nme_data.py`
  OK; NME's layer written again, the 34 long names the only lines changed.
- [Lucy] zombieFredrik, Claude: **One lane a module, in frame16 (variant 3), where it was four channels
  in one (frame40's 3, now retired).** Fredrik: "borde lucy vara EN lane och så får man lägga till
  flera?", and Pulses, Run and Loop-for-all out: "bort är bra i detta läget, för mycket rattar". A lane
  has Clk and Rst in, one output and ten knobs (Rate, Wave, Width, Phase, Swing, Steps, Fill, Rot, Prob,
  Loop); it follows a clock of 24 pulses a beat (a ClkGen's first output, or a MIDI clock through it),
  and as many as are wanted go on one clock and stay in step. The work is three turns, one a tick (the
  place and the step; the pattern and the dice; the chaos, the shape and the level), so a lane moves
  8,000 times a second where a channel moved 6,000. In NME, Wave is a row of eight buttons. **Rst now
  starts the lane at the beginning of its pattern:** it used to start it a pulse on when the clock had
  stood (the guess of how far into the pulse is held at a whole one then), so after a ClkGen's Sync the
  first step was lost; the start is now the beginning less that guess, and the clock's first pulse
  takes it on from there. Cost: 170 cycles on a lane's dearest tick (196 told the OS, about 6 % of a
  DSP); the four channels were 300 (345, 11 %), so a patch with four lanes pays about twice the old
  Lucy; half of a lane is the clock's edges and guess, which every tick does. `check_lucy.py`, sixteen
  checks on four Lucys on one ClkGen, OK (Pulses' checks out, Run's become Rst's: the ClkGen's Sync into
  every Rst, the clock off and on, the four patterns start within 0 microseconds of each other).
  `lucy.pch`, `lucy-chaos.pch` (three lanes) and `modules/knobcv/lucy-talks.pch` (four lanes) rebuilt;
  `lucy-chaos.pch` plays the same notes as before, bar for bar, and `lucy-talks.pch`'s voice still
  loads (with the Acid filter halved). `lucy_d.s` (Rate's and Pulses' routines) gone: Rate's are
  look-ups now. `check_nme_data`, `check_panel_frames`, `check_insert`, Organ's, Divider's, Op4's and
  KnobCV's checks OK. A patch made with the four-channel Lucy gets the frame. Not on a real G1.

- [Chip] zombieFredrik, Claude: **104 cycles on its dearest sample where it was 220** (32 % of a DSP as
  the OS is told; 15 now), **and two modes do what their text says, which they did not.** Every sample
  worked out the pitch and the Shape with its CV, stepped both shift registers when the step changed
  whatever the mode, and compared its way down to the mode. **Three turns, one a sample:** 0 the
  increment; 1 Shape with its CV and the short noise's tap; 2 the pulse's threshold and where the chosen
  wave is, from their tables. **One jump to the mode's code:** Mode's routine sends its distance (a
  table on the 68k from the labels). **A shift register steps in its own mode only,** when the step it
  is clocked by is not the one it last stepped at (a word each); they ran in every mode before, which
  was not heard. Modes 0 and 4 are one piece of code with two thresholds; the triangle of Mode 3 is the
  step's low four bits, turned over in the first half by one `eor`. A mode leaves its value in a1 and
  Level takes a1 as the word is. **The two faults, found by comparing with the build before:**
  **Mode 6** (the SID's pulse with triangle): with Shape over 64 the pulse is open into the second half
  of the period, where the triangle falls; the old code was silent there. It took the phase into the
  accumulator with its sign, so in the second half the bits over the word were set, and the move that
  followed the centring held the sum at -1. Shape over 64 did nothing in that mode; now it widens the
  wave into the falling half, as the text says. **Mode 7** (the SID's noise): the text says 16 clocks a
  period, the SID's; the old code gave 32. Its test for "an even step" was `and x1,a` with x1 "= 1",
  but x1 had just been given the other register's feedback bit, at bit 14, so the test never held and
  the register stepped at every step. Now it is 16: **the noise is an octave lower than it was at the
  same Pitch** (the bands above 2 kHz 2.5 to 3 dB down at C4). A patch that wants the old noise turns
  Pitch up 12. **Against the build before, the same patch in both ROMs:** Modes 0, 1, 3, 4 and 5 at
  Shape 10, 56 and 100, Mode 6 at 10, 56 and 64, three corners: the RMS within 0.00 dB, the first
  twelve harmonics within 0.8 dB where they are less than 40 dB under the strongest. Mode 2, long and
  short, at two pitches: the RMS the same, four bands within 0.3 dB. `check_chip.py` OK, twelve checks,
  its figures as before. **What is given up:** the Shape's CV is taken 32,000 times a second where it
  was every sample. `chip.asm` is written by a generator (`tools/g1mods_port/chip/gen_chip.py` in the
  private repo). Not on a real G1.
- [CSaw] zombieFredrik, Claude: **131 cycles on its dearest sample where it was 215** (31 % of a DSP as
  the OS is told; 19 now). The same saw, notch, polyBLEP and overdrive. **Three turns, one a sample:**
  0 the increment and the notch's end (as inc times (3 + 60 w) / 64, shifted, where it was a row of
  additions); 1 s, -s, s / 4 and the two steps' K with Clean already in them; 2 the increment as a
  shift that makes it 1/2 .. 1 and a quarter over that, and the increment and the notch's end taken
  with them. **A sample next to a step multiplies where it divided** (12 steps): 1 - e / inc is a
  quarter less e, shifted, times that quarter, then shifted back. The rounding's sign is which of two
  copies of those eleven instructions the sample runs, one adding and one subtracting, where K was
  negated. Level's routine sends a quarter of Level. **What is given up:** the Width's and the Notch's
  CV are taken 32,000 times a second where it was every sample. **Against the build before, the same
  patch in both ROMs, fourteen settings** (Width and Notch at both ends, Clean 0, 64 and 127, Pitch 40
  to 112, Fine 90, Level 64): the RMS within 0.01 dB in every one, the first sixteen harmonics within
  0.3 dB where they are less than 50 dB under the strongest (1.0 dB for one of them at Notch 0).
  `check_csaw.py` OK, twelve checks, every figure the same as before to its last digit. `csaw.asm` is
  written by a generator (`tools/g1mods_port/csaw/gen_csaw.py` in the private repo). Not on a real G1.
- [Swarm] zombieFredrik, Claude: **135 cycles on its dearest sample where it was 245** (36 % of a DSP
  as the OS is told; 20 now). The same seven saws, overdrive and highpass. **Seven phases are two
  words.** Saw i runs at inc + (i - 3) delta, so its phase is P + (i - 3) Q + c_i: P the sum of the
  increments, Q the sum of the deltas (each the whole word, wrapping by itself), c_i where the saw
  began. The sample adds to P and to Q, starts at P - 3 Q + c_1 and goes up the seven by Q and by the
  step from one saw's beginning to the next's: three instructions a saw (`add y1,a a1,x0` takes the saw
  before into the sum's register as it adds Q: the move has a1 as it was), nothing written, where each
  saw had its increment worked out and its phase read, added to and written. The integers are the same
  ones: the phases are what they were, bit for bit, but for where the first samples began. **Three
  turns, one a sample:** 0 the increment and delta; 1 the highpass's f; 2 two increments as a shift
  that makes them 1/2 .. 1 and a quarter over that (12 steps), and the increment taken with them:
  Clean's difference of the sums of squares is multiplied where it was divided (24 steps a sample).
  Drive's routine sends (1 + 15 Drive) / 16 and Level's a quarter of Level, so the sample does not work
  them out. **What is given up:** the Detune's and the HP's CV are taken 32,000 times a second where it
  was every sample. **Against the build before, the same patch in both ROMs, fifteen settings:** with
  Detune 0 the RMS the same to 0.00 dB and the harmonics 1 to 16 within 0.2 dB; with the saws spread
  the RMS within 0.1 dB (0.27 at Drive 127) over a quarter of a second, which is five or so of the
  saws' beats and not the same five in two runs: `check_swarm.py`'s own figure over its whole second,
  Drive 127, is 0.0565 where it was 0.0564. `check_swarm.py` OK, eleven checks, its figures as before
  (the note 0.0 cents, the outermost saws +2.6 and -3.9 dB of the middle one's at Detune 127, Clean:
  what is not a harmonic -24.4 dB where the plain sum has -14.8). `swarm.asm` is written by a generator
  (`tools/g1mods_port/swarm/gen_swarm.py` in the private repo). Not on a real G1.
- [LPG] zombieFredrik, Claude: **96 cycles on its dearest sample where it was 251** (37 % of a DSP as
  the OS is told; 14 now). The same laws. Every sample worked out the ping, the gate's amount, both
  vactrols, the cutoff, the top that passes by and the VCA's gain, and then ran the filter. **Only the
  filter and the two mixes run every sample now** (33 instructions: `mac` where there was a
  multiplication and an addition, the words read beside them). **The rest is four turns, one a sample,**
  each done 24,000 times a second, the G1's control rate, so a trigger of one control step at Ping is
  always seen: 0 the ping; 1 the gate's amount, the ping's count, v^4 and the cutoff's factor; 2 the
  vactrol, a step of four samples' worth (the rise 1 - 0.995^4, the fall 4 kshort (2 - v^4): at Decay
  0, the fastest, 2 % quicker than four steps of one); 3 the VCA's vactrol (down by kshort a turn,
  which is a quarter of it a sample), the VCA's gain, and the top that passes by as 0.0016 + 0.0064
  (1 - v)^2, which is what (t^2 + (1 - t^2) h) h^3 is at h = 0.2. A rising gate's strike into the
  bandpass is still given every sample (a word the sample's path adds), so nothing new comes in at
  24 kHz. Ring's routine sends q where it sent q / 2. **One thing found by comparing with the build
  before, not by the module's test:** the old code counted the ping down before it looked whether the
  ping was running, so on the ping's last sample a rising gate's strike went in after all, once; it is
  half of what the struck filter sounds like at 3 ms. The first try here gave it for a whole turn, four
  samples: a ping with nothing at In came out 2 to 6 dB louder. Now the ping's last turn gives a
  quarter of it, the same sum. **Against the build before, the same patch in both ROMs:** without a
  ping, Level 32 to 127, VCA 0 and Ring 127, eight settings, the last of four seconds: the same to
  0.00 dB. A ping with nothing at In (Ring 127; Ring 64 with Ping 100): the peak the same to 0.1 dB
  (0.0147 and 0.0147, 0.0270 and 0.0269), the ring within 0.5 dB over 20 ms. A ping with a sine of
  2.1 kHz at In, Decay 20, 60, 90 and 110, 5 ms at a time: within 0.8 dB, mostly 0.1. (With the patch's
  own sine of 277 Hz two runs cannot be compared in the first 20 ms: the note comes at another moment
  of the sine in each.) `check_lpg.py` OK, its six checks. `lpg.asm` is written by a generator
  (`tools/g1mods_port/lpg/gen_lpg.py` in the private repo). Not on a real G1.
- [CZ] zombieFredrik, Claude: **143 cycles on its dearest sample where it was 273** (40 % of a DSP as
  the OS is told; 21 now). The same maps, windows and limit. Every sample had the pitch's two
  multiplications, the DCW's limit, a chain of compares to the wave and another to the window, and a
  division of 24 steps. **Four turns, one a sample:** 0 half the increment, the DCW with its CV, and
  which code the other period has (Wave B, or A's when B is 0); 1 the chip's limit, d, the pivot p and
  1 - p; 2 a quarter over 1 - p (a division of 12 steps); 3 p as a shift that makes it 1/2 .. 1
  (`clb`, `normf`) and a quarter over that, and p taken together with them, so the three never
  disagree. **The sample's path multiplies:** a map's u / p is u by the shift, times the quarter, shifted
  back. Twelve steps are 11 bits, and that is enough: the pieces of a map meet where the cosine is flat,
  so a pivot a 2000th off moves nothing that is heard. **One jump to the wave and one to the window:**
  Wave A's, Wave B's and Window's routines send the code's distance from its jump (a table each on the
  68k, written by `build.py` from the labels), where they sent the number and the DSP compared its way
  down. The phase counts two periods to the word, its top bit which of the two waves, where a wrap was
  looked for and a word turned. Three windows have no branch of their own now (a triangle is the
  doubled word without its sign; the trapezoid twice 1 - u held by the move; the pulse 1 - 2u, none
  under 0). **What is given up:** the DCW's CV is taken 24,000 times a second, the G1's control rate,
  where it was every sample; and the pitch's smallest step is 0.011 Hz where it was 0.006 (half the
  increment is kept in a word: at most 0.6 cents flat at C1). **Against the build before, the same
  patch in both ROMs,** the seven waves at DCW 40, 100 and 127, the five windows on a saw and on the
  resonance, both periods' waves, Pitch 28, 100 and 112, Fine 90, 37 cases: the RMS within 0.01 dB in
  every one; the first twelve harmonics within 0.4 dB where they are less than 50 dB under the
  strongest, but for three cases where what differs is under -80 dB. `check_cz.py` OK, thirteen checks,
  its figures as before (the note -0.1 cents, a saw's harmonics -2.1 .. -2.8 dB against 1/k, a
  square's odd ones within 0.3 dB). `cz.asm` is written by a generator
  (`tools/g1mods_port/cz/gen_cz.py` in the private repo). Not on a real G1.
- [Circles] zombieFredrik, Claude: **191 cycles on its dearest sample where it was 507** (75 % of a DSP
  as the OS is told; 28 now), **and Structure does what its law says, which it did not.** The fault,
  found by reading the sixteen partials' coefficients out of the DSP's memory in the old build and the
  new: the stretch 1 + 3.84 s^2 u^2 is 1 to 4.84, and the old code took its "fraction" from a1 and its
  "whole part" from a2, but a1 is the accumulator's -1 .. 1 and a2 counts twos, so any stretch over 1
  came out as the stretch less 2: with Structure up the partials went *down* and jumped (Structure 100
  at C4, the law / the new / the old, Hz: partial 4 1202 / 1200 / 893, 8 3324 / 3319 / 867, 10 5019 /
  5011 / 221, 16 14017 / 13997 / 1439). The new takes an eighth of the stretch, which is a fraction,
  and shifts. **Every patch with Structure above 0 sounds different now**: a bell, as the page says,
  where it was something folded. The module's test had passed on "the eighth partial is no longer on
  its harmonic", which a partial gone the wrong way also is; it now asks for the fourth and the sixth
  where the law puts them (the saw's harmonics 9 and 16: +14 and +24 dB above their neighbours) and for
  the eighth harmonic, the fourth's place as a string, not to stand (-46 dB). **The cycles:** a
  partial's coefficients in four stages, one a sample, so each is new every 64 samples as before (0 the
  pitch, the three knobs with their CVs, the level's share and eps; 1 r, the brightness's weight, the
  stretch; 2 the position's weight, the frequency, the cosine; 3 the three words and the next partial,
  whose n/16 is the last plus 1/16: the table is gone). **A resonator in seven cycles where it was
  nine instructions and more cycles:** the coefficient kept as 2 r cos(w) - 1, so y = y1 + c y1 -
  r^2 y2 + g x with no doubling; the sum takes each partial's output as it is read back, so Out is a
  sample late; and the new output is written where the one of two samples ago was, so nothing is copied
  and no write reaches back. A partial's two outputs then change places every sample: the sixteen are
  walked up on an even stage's sample and down on an odd one's (the code twice, 411 words where it was
  389; 123 of X where it was 128). A knob with its CV is held to 1 by the move's own limit. A partial
  past a quarter of the sample rate is silent now (the kept coefficient has no place for a negative
  cosine), where the limit was 0.9 of half the rate: 24 to 43 kHz, heard by nobody. **Against the build
  before, Structure 0, the same patch in both ROMs:** r and g of all sixteen partials the same to six
  places; with broad resonances (Damping 0, 30 and 60, and at 30 Pitch 40, 76 and 100, Brightness 0,
  Position 0 and 64) the RMS within 0.09 dB and the saw's even harmonics within 0.2 dB. With Damping at
  90 a resonance is half a hertz wide, and there the level follows the tuning's last cent: the first
  partial at C4 is 1.6 cents sharp where it was 3.7 (the cosine is kept four times finer), and the RMS
  is 0.8 dB up as the patch is (-1.0 to +3.9 dB over eleven settings). `check_circles.py` OK, seven
  checks. `circles.asm` is written by a generator (`tools/g1mods_port/circles/gen_circles.py` in the
  private repo). Not on a real G1: the Key has the old one.
- [Docs] zombieFredrik, Claude: **`PORTING.md`, two things put right** (from the session that keeps `room`):
  Op4 has not played on the Key either (it came after the last build put there), and the Acid filter and
  Triple played there as they were before today's rewrite; and beside "a variant need not be small" the two
  things it has to watch: the modules' 68k package (64,188 bytes of 65,536 with the panel functions) and a
  voice's cycles (Circles 75 % of a DSP, CZ 40, LPG 37, Swarm 36 today; the figures are the site's bundle's).

- [Docs] zombieFredrik, Claude: **`PORTING.md` brought up to where it stands** (Fredrik: "denna borde vi väl
  kolla igenom och uppdatera också"). It described October: eleven free types, 14 KB for code, modules to
  tick, and none of December's modules. New section "Where it stands": every type number is given and a new
  module comes as a frame's variant, the OS update with all 48 modules and the panel functions is 342,872
  bytes of 393,184, the builder builds them all, a DSP's cycles are what a patch meets first. A table of
  the 31 variants (frame's type, subtype, rate, status, what, folder and test), written from
  `registry.json` and each `module.json`; Note Out and CCOut in the table of what is on the OS. The text
  agreed in October is kept, with a dated note where it no longer holds (the virtual modules, the registry,
  the builder's ticks, the notices, the private beta). The site's note about free types says the same when
  none is free ("0 type numbers are still free ()" before). Seen on the page served locally.

- [Triple] zombieFredrik, Claude: **175 cycles on its dearest sample where it was 533: a third.** It was
  79 % of a DSP as the OS is told; it is 26. The same pitches, table, shapes and mix. **The pitches in
  eight turns, one a sample:** each oscillator's octaves to an increment (the cubic for a power of two,
  three times a sample before), the two intervals from the table, and for the band-limited saw and
  square the inverse of four increments, as the shift that makes them 1/2 .. 1 (`clb`, `normf`) and a
  quarter over that (one division of 16 steps a turn): **the sample's path multiplies where it divided,
  three times a sample.** The three increments are taken together in the last turn, so the oscillators
  keep their places against each other however the pitch moves (the first try let each take its own in
  its own turn: two at one pitch then slid apart by three samples of every pitch change, and a patch
  with both intervals at 127 was 1 dB off). **The sample's path is one of six**, a straight run of the
  three oscillators for a plain saw, a plain square, each band-limited, a triangle and a sine, chosen by
  one jump whose distance a turn takes from a table at Shape and Clean (as another takes the mix's two
  weights); each oscillator leaves half its value, the second and third summed first. 580 words of code
  (433), 63 of X and the three tables. The master's word is taken 12,000 times a second where it was
  every sample: an audio-rate modulation of the master reaches the three at that rate. **Against the
  build before, the same patch in both ROMs, the RMS of eight settings:** within 0.01 dB (0.08 at Pitch
  20 and 100). That comparison, not the module's test, is what found the band-limited shapes at half
  their level in the first try (16 steps of `div` give 15 bits and the sign's): `check_triple.py` has a
  check for it now, a band-limited saw and square against the plain ones (-0.01 and +0.00 dB), and
  passes as before (the note within 0.1 cent, the shapes' harmonics, the intervals, Level, Clean: what
  is not a harmonic 8.7 dB down on the three's average). `triple.asm` is written by a generator
  (`tools/g1mods_port/triple/gen_triple.py` in the private repo). Not on a real G1.
- [Acid] zombieFredrik, Claude: **153 cycles on its dearest sample where it was 312: half** (Fredrik, after
  `lucy-talks.pch` met the one-DSP wall: "ska vi se vad som går att banta på cykler i de tidiga
  modulerna, t.ex. acid"). The same equations and constants; what changed is when things are done, the
  way that took the Kick from 490 to 119. **The coefficients in four turns, one a sample:** F, the
  cutoff with CV and KBT to fx; B, b0, with its division of 24 steps; K, k's polynomial of the fifth
  order; G, the resonance, the output's gain and k r for the feedback. Each is new 24,000 times a second,
  which is a stock filter's rate and CV's own. **The sound's path reads its words in the order they lie
  in** (a word beside an instruction costs nothing, a word by its place behind r3 costs two cycles), the
  ladder's states one after the other; Drive comes from its routine as an eighth of the gain it gives,
  so the path has one multiply for it and not two. 190 words of code (215), 47 of X (49); told the OS
  176 (359): **22.5 % of a DSP where it was 45.9**. `check_acid.py`, OK, and its figures against the
  suite's run before: the same within 0.1 dB (the gain at eight harmonics with Cutoff at 127; +18.3,
  +20.4 and +28.8 dB at the resonance for Cutoff 50, 64 and 80; KBT; Drive's RMS), 0.5 dB at -79 dB.
  The RMS of four settings before and after, the old tree's ROM against this one: the same to 0.01 dB.
  `acid.asm` is written by a generator now (`tools/g1mods_port/acid/gen_acid.py` in the private repo).
  Not on a real G1. `lucy-talks.pch`'s one voice is at about 74 % of a DSP with it (97).
- [Lucy] zombieFredrik, Claude: **Lucy's control and port texts for the page, as she is with a clock**
  (`module.json`: `controls`, `inputs`, `outputs`): Pulses in place of Tempo, the Clk input, Phase as moving a
  channel later, chaos from 55. Checked: every name is one of `nme-modules.xml`'s and every control and port
  has a text; `tests/check_web_bundle.py` ok on room's 049c97a.

- [Web] zombieFredrik, Claude: **the site with every module, and the builder without ticks** (Fredrik:
  "allt får rum och vi ser till att allt fortsätter få rum"). What was wrong with the modules that came after
  the site: the builder did not load at all (`patch_rom.py` imports `packos`, which the bundle did not carry;
  nor Wave's banks, Speak's phrases and model, `lib/`, a `LICENSE`), a frame's variant showed "type null" and
  sorted nowhere, its cycles were the figure typed in its `nme-modules.xml` (Acid 4.0 where the build counts
  45.9 % of a DSP), its patches and source linked to `main`, and its picture was a made-up panel.
  `web/make_bundle.py` now carries whole folders (`tools/`, `system/*`, `lib/`, each module's) minus what
  `LEFT_OUT` names, so a file a build starts to read needs no change there; a variant gets its frame's type
  and its subtype ("type 109 · variant 19"); the cycles are the ones NME gets (`make_nme_data.with_load`);
  the example patches are served by the page; a module without a picture is drawn from its `nme-theme.xml`
  as the designer draws one; its `LICENSE` is a section of its page. **New in `module.json`: `controls`,
  `inputs`, `outputs`**, what each one is for by the name `nme-modules.xml` gives it, shown beside it (a name
  the module does not have stops the bundle); written for thirty of zombieFredrik's modules from their code,
  build and tests (not KnobCV, which is being reworked; not played). **The builder builds every module**: the
  ticks, "Add to my build", the "+" on the cards and the count of what is ticked are gone, the list is a
  list, and the room bar measures the OS update against what an update has room for (all 48 and the panel
  functions on Clavia's 3.03b: 342,032 bytes of 393,184) where it measured the package against 8 KB. The
  "played on a real G1" figures and the `real_g1` field are gone with them (Fredrik). About: who made what,
  both names (the Patreon and Donate buttons are Animatek's and say so: "Support Animatek:"); the guides and the README no longer say to choose modules. New test
  `tests/check_web_bundle.py`: the bundle's 250 files alone, in an empty folder, build all 48 modules and
  the panel functions through `web/builder.py`, and the ROM and the OS update are the repository's byte for
  byte (ok). In a browser, from `web/` served locally: the builder loads, takes Clavia's 3.03b updater,
  says "48 modules and the panel functions: 334.0 KB of the 384.0 KB an OS update has room for", and its
  build gives `g1mods-all-panel-os.bin`, 342,032 bytes, sha256 `30124408a0fa8321…`: the same file
  `web/builder.py` gives on the command line. A build takes the page about half a minute, as before, with
  the page not answering meanwhile. Not done: Spanish for the modules' texts, captures from NME for the
  pictures, the texts tried by ear. What the texts' writers found against the modules' own "about" is in
  the commit's message.

- [KnobCV] zombieFredrik, Claude: **`lucy-talks.pch` grown at Fredrik's word: a word broken into the
  sentence now and then, and an acid bass line, all on one Lucy.** Lucy's channel 3 (a Gate in a pattern
  of its own, 2 in 7) is added to the chaos that chooses the word, in a stock control mixer before the
  KnobCV: at its steps another word is said, and against the sentence's four steps that comes round after
  28 (in the bench: the same four levels eight rounds running with its Fill at 0; other words at other
  places round by round with 2, the eighth round like the first). Channel 4 (sixteenths, Chaos, a bar of
  sixteen) is a bass line: through a control mixer and the scale quantiser into a stock saw's pitch, the
  saw through the Acid filter, an AD envelope on the ClkGen's four pulses a beat opening the filter and
  shaping the note (read in the bench with the filter open: whole semitones, 39 51 - 44 44 46 44 47 42 44
  44 46 44 46 42 47, the same every bar). **Two things learnt making it:** the scale quantiser's
  semitone is what an oscillator's pitch input takes at 127 (a Constant's unit there is half a semitone:
  measured, +1, +3, +5 and +12 semitones for 1-4, 6-8, 12 and 24); and **one voice is one DSP**: the
  first try, with a second Lucy for the bass, was 107 % of a DSP by the modules' own figures and loaded
  silent; as it is the voice is at about 97 % (the Acid filter 46, Speak 21, Lucy 11, the saw 11).
- [Tests] zombieFredrik, Claude: **the whole suite with Lucy on its clock and KnobCV's reload fix: 54
  tests, all OK.** Two images with the local banks, `all+panel` with `G1MODS_TABLE=top`, with and
  without `G1MODS_HELLO=1` (370,024 bytes each; the package 64,304 and 64,182 of 65,536), each through
  the Key boot ROM's update utility in G1-Emu's bench: started as 3.09, eleven patches the same from the
  flash as from the rack ROM, noise in the RAM twice, a store in a bank, a new start, back to 3.03b.
- [KnobCV] zombieFredrik, Claude: **a patch loaded again lost what the module had given** (Fredrik, in the
  emulator: "när jag bytte patch och tillbaka var det något som inte hade sparats"). Stored in a bank
  from the panel and loaded from it, the OS puts every parameter at its own value, and the module's
  record is where it was (the same address, the same type): the poll took it for the module it already
  followed, with its value given, and gave nothing until In moved; with a Constant in In, never. Shown in
  the bench: note 95 as uploaded, 64 after the load. Now the module's word has a bit, set for the first
  half second after its data is set up (a count of ticks from 0 in the DSP), and when the bit goes out
  the poll gives the parameter its value again: 95 after the load. `check_knobcv.py`, thirteen checks,
  OK, the new one this. Not covered by it: a parameter put back at its own value by something that does
  not load the patch (a variation of the panel functions recalled with the same value, the other of a
  pair worked out together), which is as before until In moves.
- [Lucy] zombieFredrik, Claude: **Lucy follows a clock: Clk in, no tempo of its own** (Fredrik: "har inte
  lucy clock in, varför har den egen klocka? vi ska ju följa nms konventioner där det går", and on what
  to keep: "ta bort - försök att minimera modulernas dubblering av funktioner - det är fortfarande en
  modular synth. men run är ju nice. och kanske att man kan justera tempot FRÅN klockan"). Inputs Clk
  (new, input 0) and Rst (now input 1). **Tempo is gone; in its place Pulses**, how many pulses of the
  clock are a beat: 1, 2, 3, 4, 6, 8, 12, 16, 24, 32, 48 or 96 (24: the ClkGen's first output and a MIDI
  clock as they are; 4: its second output; 12 on a clock of 24 is twice as fast, and locked). Run stays.
  **How:** a channel's place in a pair of steps is kept as it was at the last pulse, and every pulse adds
  the same, rate / (48 n) of the pair's 2, which `lucy_d.s` (new: Rate's four routines and Pulses', once
  in the package, 328 bytes) works out as 48 bits from the two knobs, rounded up so that a step on a
  pulse is there at it. Between two pulses the place goes on by how far into the pulse it is, by a guess
  of the pulse's length (64 over its ticks), which every pulse trims by where the guess had come, 2 (1 -
  h) of it, a half or a double at most; the guess is held at the next pulse, so nothing runs ahead of the
  clock and with no clock everything stands. A model of the arithmetic first (the steps even again 4 steps
  after a tempo four times as fast or as slow). **Also: Phase makes a channel later**, as its text says
  (the code added it to the place, which is earlier; found by the session that writes the modules' texts
  for the site, as was the Chaos text's Width: four values from 35 and eight from 51, not 31 and 50).
  287 words of code, 131 of X, **300 cycles on the dearest tick (247)**, 345 told the OS, 11 % of a DSP;
  not trimmed yet. `check_lucy.py`, sixteen checks, OK: a beat of 0.5, 0.25 and 1.0 s at Pulses 24, 12
  and 48 on the ClkGen's 24 a beat and at 4, 2 and 8 on its 4; another tempo (a beat is 24 of its
  pulses); /2 to x48; x1, x3 and x8 within 83 microseconds of a pulse at every step; the clock stopped for
  a second (no step, a ramp does not move) and started; nothing in Clk; Phase at 32, 96 and 127; and all
  that was checked before. `lucy.pch` and `lucy-chaos.pch` have a ClkGen. **A patch made before this has
  Tempo's value where Pulses is, and nothing in Clk.**
- [KnobCV] zombieFredrik, Claude: **`lucy-talks.pch`**: Lucy, KnobCV and Speak. Lucy's Chaos, through the
  KnobCV, turns the knob assigned to Speak's Phrase; another channel is Speak's trigger, a quarter of a
  step late so the word is there: a sentence of four words, the same every round, another with Loop.
  Played in the bench on an image with the sixteen local words: four levels in turn, the same four
  rounds running.
- [Tests] zombieFredrik, Claude: **the whole suite with KnobCV's poll at one pointer a turn: 54 tests, all
  OK** (`check_flipflop.py` among them; `check_micro.py` has no Micro image here and says so).
- [KnobCV] zombieFredrik, Claude: **its poll made the FlipFlop miss its clock: one pointer and one module a
  turn now** (the suite: `check_flipflop.py` FAILED with KnobCV in the build, 7 of 15 Q changes off a
  clock edge, and OK with its poll left out, the module itself still there). The first poll was Note
  Out's way as it stands, 8 module pointers a turn, a third beside the two that are there; this file's
  entry of 2026-11 on the Scope's poll says the same of 16 ("the main loop has very little to spare ...
  worth remembering before anything else is hung on that call"), and it was not read first. Now a turn
  looks at 1 of the 1,024 pointers (a new module is found within a third of a second) and at one of the
  modules it follows, each in its turn. `check_flipflop.py` OK again; `check_knobcv.py`, twelve checks,
  OK, the new one the FlipFlop's patch toggling on its 48 Hz clock with a KnobCV beside it fed an audio
  oscillator: 288 clock edges, 288 Q changes, none off an edge, while the parameter is given a new
  value 672 times a second. Also: the thru output is kept in b across the nop slot (the entry below says
  why). It is still a poll of its own on that call; one shared by the three would be less load than
  today's two.
- [KnobCV] zombieFredrik, Claude: **a new module, a prototype: a CV that turns a knob** (frame8's variant
  38; Fredrik's idea: "tänk om man kunde assigna en ratt på panelen ... sen gör vi en modul CTRL-to-Knob",
  and "en attenuator och sen svänga från där ratten står"). In, In thru; Knob (1-18) and Amount. The
  parameter the panel's knob Knob is assigned to in the patch's knob map follows In around the value it
  has, by Amount of its range (In at +64 units and Amount at 127: the whole range up), kept to its ends.
  So any parameter gets an input: a bank, an algorithm, a rate, a filter's type. **How:** the DSP leaves
  In times Amount as a whole number of 127ths (8 words of code); `knobcv_poll.s`, chained on the main
  loop's first call with Note Out's and CtrlSend's polls and written after them, reads that word, looks
  the knob up in the slot's knob table (`+$5C36`, four bytes a knob), takes the parameter's own value
  from its module's record and its maximum from the type table, and gives the sum to the OS's own
  "to the DSP" routine (`$10D8D8`, the one system/panel uses): the value in the patch stays, the editor
  is told nothing, and at Amount 0 the parameter is where it was. It acts only when the value to give or
  the parameter's own value has changed, for one module a turn; a parameter it no longer turns (Knob
  turned, the knob assigned anew, the module deleted) gets its own value back; a knob on a morph group
  is left alone for now. A type's parameter count guards the knob table's entry. 882 bytes with its
  state; the package 1,210 bytes more. **Its limit, found by its own test:** parameters worked out
  together from the patch's values (an oscillator's coarse and fine pitch) undo each other: when the
  other of the pair is turned, by hand or by a second KnobCV, this one's is at its own value until In
  next moves. `check_knobcv.py`, eleven checks, OK: +31 and -32 semitones for In at +16 and -16 units,
  half at Amount 64, the parameter's two ends, another knob, the Constant and Amount and the parameter
  itself turned while it plays, what it no longer turns coming back, in the common section with one and
  four voices, two in a patch on two modules, noise in the RAM at three seeds, `knobcv.pch`.
  **Seen on the way, in Note Out and CtrlSend:** each writes its thru output after the nop slot from
  y0 or y1, which the next module's word 0 (run in that slot) may write: CtrlSend's word 0 loads y0,
  so a Note Out before a CtrlSend, or before another Note Out, puts the next module's input on its
  thru. KnobCV keeps its thru in b, which a word 0 never writes. Not changed in the two here.
- [Tests] zombieFredrik, Claude: **the whole suite with Lucy as she is now and the start option in the
  tree: 53 tests, all OK** (`check_micro.py` has no Micro image here and says so). Four images with the
  local banks, 369,740 bytes each: `all`, `all+panel` with `G1MODS_TABLE=top`, `all+panel`, and the
  second of them with `G1MODS_HELLO=1`; each went through the Key boot ROM's update utility in G1-Emu's
  bench, started as 3.09, played nine patches the same from the flash as from the rack ROM, twice with
  noise in the RAM, stored in a bank, started again, and went back to Clavia's 3.03b. The fourth's start
  from the Key boot ROM and its flash: the LED bar's six stages, "NORD MODULAR / V3.03", our two
  screens, the synth's name. Not on a real G1.
- [Lucy] zombieFredrik, Claude: **Rnd has a throw of its own, and keeps its value through the steps that
  do not sound** (a reviewer's second note: one throw of the dice decided both whether a step sounds and
  what Rnd's value is, and a step sounds when the throw is under Prob, so with Prob at 64 Rnd only ever
  gave the lower half of its range, at 20 the lowest sixth; and Rnd was still 0 at a rest, which Chaos and
  Glide no longer are). Now a step throws twice, the first for Prob, the second for Rnd's value (and the
  second is what the dice go on from); and Rnd's value is replaced only when the step sounds and is given
  whatever the step does, as the chaos is. 237 words of code, **247 cycles on the dearest tick (239)**,
  285 told the OS. `check_lucy.py`, thirteen checks, OK: with Prob at 64 a new value at 67 of 126 steps,
  kept through the others, 68 values from 0.029 to 0.989, 34 of them over a half.
- [Build] zombieFredrik, Claude: **the start dressed up, as an option: `G1MODS_HELLO=1`** (Fredrik's two
  wishes; a proposal, off unless asked for: without it a build is the same ROM byte for byte). (1) **The
  knobs' LEDs fill as a bar while the OS is unpacked**: `tools/unlz_leds.s`, the unpacker with five
  instructions more where it fetches a control byte, which put a byte in the LEDs' latch (`$202004`) and
  choose the three knob rows at once (`$202005`), so whole columns of three knobs light and nothing has to
  take turns; the byte is read off how far the unpacked bytes have come, a column a 64 KB. 106 bytes (74);
  `packos_tail.s` takes the unpacker's length by `--defsym` (`packos_tail_leds.m68k`), `packos.compose`
  has `leds=`. The boot ROM writes both latches itself as it starts (its `$BA`-`$CA`), so they answer
  before the OS is entered. (2) **Two screens of ours in the OS's start message**: `system/hello/hello.s`,
  122 bytes in the package. The OS's routine writes "NORD MODULAR" and "V3.03", waits 500 ms, writes the
  synth's name and waits again; the two instructions before the name (`$102CA2`, `$102CC2` in the 3.03b)
  become a jump to ours, which shows "G1-Mods v4.04" over "Animatek" and then over "+ zombieFredrik", 600
  ms each, puts the version's line back and goes on. The delay routine and the name's address are read
  off the image. The IAm is 3.09 as before. In G1-Emu's bench (a local addition that prints the display
  and the LED rows through a start): the bar's six stages between 220 and 1,180 ms, the OS's own
  message at 1,700, ours at 2,200 and 2,780, the name at 3,400; the start is 1.2 s longer for the screens
  and 0.08 s for the bar. Not on a real G1.
- [Lucy] zombieFredrik, Claude: **Chaos and Glide keep their value through the steps that do not sound**
  (a reviewer's note the same morning: every shape is multiplied by "the step sounds", so in a pattern with
  gaps, or with Prob under 127, the chaos fell to 0 at each rest and Glide jumped; "no jumps" held only
  with every step sounding). Now a step that does not sound leaves the chaos where it is (the map goes a
  step on only when the step sounds: the pattern is its clock) and the two shapes give their value
  whatever the step does; the other shapes are 0 at a rest as before. No branch for it on the dearest way
  through: the new value is taken back with a `tfr ... ifeq`, and the value before is then the same as
  the value, so Glide's line is flat. 228 words of code, **239 cycles on the dearest tick (236)**, 275
  told the OS. `check_lucy.py`, twelve checks, OK: in a pattern of 3 in 8, Chaos within 0.0004 of the map
  at the steps that sound and exactly where it was at the others, Glide flat through them, neither at 0.
- [Tests] zombieFredrik, Claude: **the whole suite with Lucy's chaos: 53 tests, all OK** (`check_micro.py`
  has no Micro image here and says so, as before). `all` and `all+panel` (the usual layout and
  `G1MODS_TABLE=top`) with the local banks are 369,684 bytes each, the package 60,512 and 62,612 of
  65,536, and each went through the Key boot ROM's update utility in G1-Emu's bench, started as 3.09,
  played nine patches (`lucy-chaos.pch` among them) the same from the flash as from the rack ROM, twice
  with noise in the RAM, stored in a bank, started again, and went back to Clavia's 3.03b. Not on a
  real G1.
- [Lucy] zombieFredrik, Claude: **chaos: two more shapes, Chaos and Glide** (Fredrik: "eller om kaos kan in
  i Lucy?", where a chaos module of its own was the other way). Every channel has a logistic map,
  z = r z (1 - z), which goes a step on at each of the channel's steps; Chaos (Wave 6) is its value held for
  the step, Glide (7) goes straight from the step before's value to this step's. Width, which only Gate
  used, is how wild it is: r from 3.25 to 3.99, so two values in turn at 0 to 30, four from 31, eight from
  50, chaos from about 55 with its islands of order (three values at 99 and 100); the knob's routine
  writes r / 4 as a second word. With Loop on, a pattern's first step starts the chaos from Loop's number
  and the channel's own, as it does the dice: the same line every round. r under 4 and 24 bits keep it off
  0, where it would stay: 0.006 to 0.999 at Width 127 (a model of the code's arithmetic, every Width from
  40 starts). Three words a channel more: 118 of X, 223 of code, **236 cycles on the dearest tick (220)**,
  272 told the OS; the package 120 bytes more. `check_lucy.py`, eleven checks, OK: each of 75 steps within
  0.0004 of the map on the step before, two values in turn at Width 0, a glide's end where the next
  starts, and the chaos the same every round with Loop on.
  `lucy-chaos.pch` to hear it: the chaos into an oscillator's pitch, a pattern of 5 in 8 as its level, a
  glide on its pulse width; with Loop at 3 the bench reads the same five notes every bar, at 0 no two bars
  alike.
- [Tests] zombieFredrik, Claude: **the whole suite with Op4 and Lucy as they are now: 53 tests, 52 OK and
  `check_acid.py`'s KBT case, which is the entry below** (run before its fix; alone after it: OK). Both
  panel tests once more with `G1MODS_TABLE=top` and the two new modules in the build: 19 checks and
  `check_panel_frames.py`, OK. `all` and `all+panel` (the usual layout and `G1MODS_TABLE=top`) with the
  local banks are 369,532 bytes each, 23,652 under an update's limit, and each went through the Key boot
  ROM's update utility in the bench: update, IAm 3.09, eight patches (`op4.pch` and `lucy.pch` among them)
  against the same image from the rack ROM, noise in RAM, a store in a bank, a new start, and back to
  Clavia's. The package is 60,392 bytes, 62,492 with the panel functions, of the 65,536 before `$340000`.

- [Tests] zombieFredrik, Claude: **`check_acid.py`'s KBT case no longer reads the noise.** It took the
  harmonic that Reso lifts most out of sixteen; at E5 the sixteenth lies under the filter's own noise,
  which resonance raises as well (-109 dB against -129), 20 dB "lifted" and level with the second
  harmonic's real 20. Which of the two won turned on the last decibel: it passed until a build whose
  package was 16 bytes longer (nothing of the Acid's changed; the note found the oscillator a few
  samples elsewhere). Now only harmonics the plain filter leaves above -100 dB count. The Acid as it
  was: harmonic 2 lifted by 20 dB at KBT 0, the same harmonic an octave up at KBT 127.

- [Lucy] zombieFredrik, Claude: **from 416 cycles a tick to 220** (Fredrik: "maybe a bit dense / heavy?
  Anything to optimize?"). Two things: **one channel a tick** where it was two (a channel moves 6,000
  times a second: an edge within 167 microseconds, a channel up to 125 after the first), so the channel's
  code is there once, not twice; and **Wave as a branch by a register**, the shape's distance from the
  branch written by the knob's routine (`build.py` reads the distances off the source's labels) where it
  was five compares in a row. 199 words of code (370), 106 of X, 220 cycles on the dearest tick, 253 as
  the OS is told: 8 % of a DSP (15). `check_lucy.py`, all ten: OK, the same figures.

- [Lucy] zombieFredrik, Claude: **Loop, a Sine, and the outputs at the right** (Fredrik's list for the
  clock: its own multiplier or divider a channel, Euclidean rhythms, a chance a trigger, a phase offset,
  swing, LFO shapes in time, random sequences that loop, one reset; the first five and the last were
  there). **Loop** (a fortieth-frame knob, 0 to 127): from 1 up every round of a channel's pattern starts
  the channel's dice from the knob's number and the channel's own, so Prob's gaps and Rnd's values come
  back each round, a sequence as long as Steps; another number is another sequence, 0 is free. Each
  channel has dice of its own for it. **Sine** takes Hump's place: a whole cycle a step from 0 to the top
  and back (the parabola the oscillators' sines start from), so a slow Rate is an LFO in time. In NME the
  four outputs are at the right of their rows ("output low or right, not left"); Op4's two already were
  at the bottom right. 370 words of code, 106 of X, **416 cycles on its dearest tick** (479 as the OS is
  told; control rate, so 15 % of a DSP). `check_lucy.py` with Sine's three places and Loop (three rounds
  of eight the same at Loop 5 and at 6, other values at 6, no two alike at 0): OK.

- [Lucy] zombieFredrik, Claude: **a new module, a prototype: Lucy's Gym, four clocked channels** (frame40's
  variant 3, control rate). One tempo (40 to 167 beats a minute) and four channels, each with a Rate (a
  sixteenth of a beat to forty-eight a beat, twenty of them), a Wave (Gate with Width, Down, Up, Tri, Hump,
  Rnd), Phase, Swing (the pair's second step later, to seven eighths), a Euclidean pattern (Steps, Fill,
  Rot) and Prob. Rst in, Run, four outputs. After what the racks' clock and modulation modules do; written
  new.
  How it is made: two channels a tick, one piece of code written out twice on four blocks of words. A
  channel's place in a pair of steps is 48 bits and its step is Tempo's word by Rate's, whole numbers
  both, so the four never part. A new step moves the pattern's count Fill up and Steps down and sounds
  when the count is under Fill. **A pattern's three knobs each write what the three make together**
  (Fill held at Steps; where the count starts, (Rot * Fill) mod Steps): a value routine is given the
  writer's request, not the module's record, so it takes the record as the OS's loop that calls it has it
  at that moment, a4's entry for the module in a2's place (read in the OS at `$10DA00`: the one caller of
  a type's value routine; seen with `G1_WATCH_PC`). 340 words of code, 98 of X; 380 cycles on its dearest
  tick, a quarter of that a sample. 4,240 bytes of the package.
  `modules/lucy/check_lucy.py`: the patch (a beat, eighths, sixteenths swung 0.0833 and 0.1667 s, 3 in 8) on
  one grid; Tempo 20 and 127; six rates; Swing 0, 28, 63; ten patterns against the rule, with Rot, and Fill
  and Rot turned while it runs; Prob; the five other shapes, Width, Phase; Run off (nothing) and on (the
  four start within a tick). No clock input, level or offset yet.

- [Build] zombieFredrik, Claude: **`G1MODS_TABLE=top` or `below`: the moved type table at the other of its
  two places.** `below` in a build without the panel functions puts it at `$1DB000` (where a build with
  them has it); `top` in a build with them leaves it at `$1E5000` and puts their variations right below
  it, `$1DB000`-`$1E5000` (the one address of theirs in `panel.m68k`, `lea VARS,a1`, is changed when the
  build places it). For a real G1 that hangs at a start with `all+panel` and not with `all`: the two
  builds differ in the panel functions and in where the table is, and these tell the two apart. Both
  panel tests pass either way (`G1MODS_TABLE=top system/panel/check_panel.py`, 19 checks, and
  `tests/check_panel_frames.py`); the default is unchanged, image for image.

## 2026-12-10

- [Op4] zombieFredrik, Claude: **a new module: a voice of four operators** (frame40's variant 2, the first
  audio module in that frame, and the first with forty parameters). Four sines that move each other's
  phase, wired by one of eight algorithms; each has Ratio, Fine, Detune, Level, an envelope (Attack, Decay,
  Sustain, Release) and Velocity; Feedback on operator 4, Bright on all the modulation inside, with an
  input. An input into each operator's phase, as strong as an operator: another Op4 there makes eight
  operators, anything else modulation no algorithm has. A second output with operator 3 alone. A new key
  starts the four phases from 0.
  How it is made: the operators are worked out 48,000 times a second, two a sample (4 and 3, then 2 and 1),
  the output held for two samples; one operator's envelope each turn A (12,000 times a second each), one
  of twelve other jobs each turn B (the gate, the steps, the velocity, Bright, the levels: 4,000 times a
  second each). The four envelopes are one piece of code on four blocks of words; a block says where its
  operator's two levels are and where the next block is. An envelope that rises is kept below 0, as its
  level less 1, so its sign is its state. 329 words of code, 105 of X, 133 cycles on its dearest sample,
  153 as the OS is told: four voices a DSP beside a MasterOsc and an output (G1-Emu counts 128.5 a sample
  on average, and 215 of 864 left on a DSP with four). It takes 5,496 bytes of the package, the most of
  any module: forty parameters, three tables of 128.
  `modules/op4/check_op4.py`, 28 cases against the module worked out in floats: each operator alone (level
  within 0.01 %, pitch within 0.03 cents, harmonics 63 dB under), Ratio, Fine and Detune, Level's half a
  decibel a step, every line of the eight algorithms, of Feedback at 40, 80 and 127, of Bright and its
  input, of a second Op4 into In 1 and of Out 3 within 0.01 dB of the model's; Attack's, Decay's and
  Release's times, Sustain's level, the key let go while the envelope rises, Velocity's rule; nothing
  without a note. The whole suite with it: ALL OK, 52 tests. Written by
  `tools/g1mods_port/op4/gen_op4.py` and `gen_nme.py` in zombieFredrik's work repository.

- [Tests] zombieFredrik, Claude: **the whole suite with the margin and the changed Reverb: ALL OK**, 51
  tests (`G1_BOOTMS=4000 tests/run_all.py`). `all` and `all+panel` built with them and local banks are
  363,848 bytes each, 29,336 under an update's limit, and went through the Key's boot ROM's update utility
  in the bench: update, boot (IAm 3.09), twelve patches within 0.3 dB of the same image from the rack ROM,
  a store in a bank, a new boot, and back to Clavia's with sectors 0-5 as before.

- [Reverb] zombieFredrik, Claude: **a large Size no longer sounds metallic.** On a real G1 the Reverb at
  full Size was "a little distorted, metallic". The network runs once every 4 to 19 samples and its output
  was held in between, a quarter of the way a sample: at Size 127 a 262 Hz sine came back with mirrors at
  4,791 and 5,314 Hz only 29 dB under it. Now the wet sound goes along a line from one round's to the
  next's (a step a sample, worked out when a tank is done), and the diffusers get the mean of In L and In R
  over the round, not one sample of them. The same sine, fully wet, everything but the tone: -72.3 dB at
  Size 0 (was -48.7), -58.2 at 48 (-35.0), -47.7 at 127 (-25.6); the mirrors at Size 127 at -51; the levels
  the same. Size's routine writes one more word (one by a round's samples); 161 cycles (was 150), 414
  words of code, two more X words. Checked: `check_reverb.py` with its model changed the same way, 17
  cases; the suite below.

- [Builder] zombieFredrik, Claude: **the cycles the OS is told have a margin of 15 %** (`declared()` in
  `g1rom.py`, `G1MODS_CYCLE_MARGIN`; 0 is the count as before and gives the same image byte for byte). On a
  real G1 (a Key) six Organ voices and a Rotary on one DSP ran out of time where five were clean, and the
  OS, told G1-Emu's count, had put them all on one DSP with three idle. With the margin the sixth voice goes
  to the next DSP and five still fit one, in the bench (`NOTES.md`, "A margin on the cycles"). NME's load
  figures follow. Checked: the bench with margins 0 to 0.30, five and six voices; the suite below.

- [NME data] zombieFredrik, Claude: **the modules' names are clear of their top row's labels in NME.** NME
  draws a module's name at the top left; on twelve of zombieFredrik's panels the first knob's label sat on
  it or the labels ran into each other. The top row moved right of the name and spaced evenly up to its
  last column on Circles, CSaw, CZ, Snare8, Source, Speak, StrikeFold, Swarm, Triple and Wave; labels
  shortened on Circles (Stru, Brt), Kick9 (Dec, Pun, Acc), Monk (VCV, Brth), Rotary (Spd, Acc, Dop), Source
  (Len, Sprd), Swarm (Detun) and TZFM (Fbk, which ran off the panel). `nme-theme.xml` only. Looked at in
  pictures NME takes of itself with all 28 on one patch, before and after; `tests/check_nme_data.py` OK.

- [NME data] zombieFredrik, Claude: **the long names of the modules by zombieFredrik end "(G1M-zF)"**
  where they ended "(G1-Mods)": the 28 modules and the three frames whose `module.json` says that author,
  their `nme-modules.xml` only. A module's long name is what NME shows in its browser and tooltips, and it
  says whom to ask. Checked: `tests/check_nme_data.py` OK; NME's layer written again, 31 lines changed in
  `mods-modules.xml`, all long names.

- [Builder] zombieFredrik, Claude: **the modules' data left in the flash is the default layout**
  (`G1MODS_PACKOS` unset is `data`; `G1MODS_PACKOS=0` gives the layouts before it, for `all` the same image
  byte for byte), and **[Panel] the variations' blocks are 2,048 bytes, not 4,096** (`panel.s`: `VAR_SIZE`,
  `VARS` at `$1DE000`; the moved type table at `$1DB000`; `panel.m68k` assembled again). `all` is 49,958
  bytes of RAM where it was 123,846, and `all+panel` builds again (52,058 of the 86,016 it now has; it had
  45,056). NOTES.md, "The data in the flash by default". Checked: `G1_BOOTMS=4000 tests/run_all.py`
  ALL OK, 51 tests: `check_panel.py` and `check_panel_frames.py` with them (`all+panel` builds), and
  `check_flipflop.py` and `check_ctrl_send.py`, whose cases follow what the RAM holds at the start (this
  layout clears the RAM after the OS, as Clavia's own image leaves it). Both images through the Key boot
  ROM's update utility in G1-Emu's bench, booted, played, a patch stored in a bank, and back to stock.
- [Modules] zombieFredrik, Claude: **ChipArp, Source, the Reverb, Wave and Speak are frame8's variants 33
  to 37** (they were frame16's 3 to 7, with eight parameters of padding each: frame8 was full). Their
  patches, tests and texts follow; frame16's 3-7 had never been published and are free again. Checked:
  each one's own test at its new place; `G1_BOOTMS=4000 tests/run_all.py`: 51 tests, the four that fail
  are `check_ctrl_send.py` and `check_flipflop.py` (the layout's pair, as before) and `check_panel.py` and
  `check_panel_frames.py` (`all+panel` does not fit its 45,056 bytes, as before); `check_aliases.py` has
  nothing to run and passes. Through NME on the emulator's app each of the five loads and gets its voices.
- [Builder] zombieFredrik, Claude: **the aliases are out** (`registry.json`: `aliases` empty, their
  subtypes `retired`, which `patch_rom.py` refuses to give again). They showed that any module can be a
  variant (NOTES.md, "Every module as a variant") and took 2,356 bytes of a package with 296 left.
  `Build.alias` and `tests/check_aliases.py` stay. The package of `all` on the 3.03b: 126,680 to 123,846
  bytes with the line above.
- [Builder] zombieFredrik, Claude: **a frame two blocks wide, and a subtype the build does not have.**
  `registry.json`'s `wide` gives frame8 two of the OS's four blocks of 32 internal types (subtypes 1-64 on
  type 109; frame16 and frame40 have the other two, none is left for a fourth frame). The frames' scan
  counted a variant in a second block from its own block; it now looks the frame up from the table's start.
  And a subtype between two that are built made the whole patch silent (an internal type nothing had
  registered): the frames' table is followed by a bit for each internal type the build has, and the scan
  gives the frame where it is clear. NOTES.md, "A frame two blocks wide". Checked:
  `modules/frame8/check_frame8.py` with its new cases (subtype 9 between two built ones and 60 past the
  last are the frame, the patch's other module plays), Speak's test at 109/33 and then 109/37.

## 2026-12-09

- [Tests] zombieFredrik, Claude: **five tests follow the image's layout.** With the six ports in `all`,
  `check_counter8.py`, `check_note_out.py` and `check_osc_string.py` failed and `check_flipflop.py` and
  `check_ctrl_send.py` passed; with the same modules in another order in `registry.json`'s `build` it is
  the other way round, as it was before. The modules had not changed (the old set builds to the same
  bytes). The order is now the one where the two known ones fail (the six new modules before the drums),
  so a new failure still shows as a new name. NOTES.md, "Five tests that follow the image's layout".
  Checked: the five tests in both orders, and on the base branch with `G1_BOOTMS=4000` and with
  `G1_RAMNOISE` 1 and 2 (the base's picture each time).
- [Modules] zombieFredrik, Claude: **the six ports in one build** (ChipArp, Source, the Divider, the Reverb,
  Wave, Speak; frames 116 and 119): the registry's lists and README's table put together, frame16's list
  of variants, `out/dspasm-source.asm.json` after its source's comment changed. `check_reverb.py`: the
  mean a tail may have over its last second is a tenth of the tail's size, where it was a fiftieth: in
  the build with all of them the burst is another stretch of the noise and a tail that still rang had
  2.7 %, which is not an offset. The rack ROM's package is now 126,680 bytes of the 126,976 its RAM
  gives (296 left: the next module needs `G1MODS_PACKOS=data`), and the bench's 1,500 ms wait for a
  ROM's boot is used up: the tests need `G1_BOOTMS=4000` on this build.
- [Modules] zombieFredrik, Claude: **Speak, speech from LPC frames (frame16's variant 7).** From NM
  3.03 Dirty's Speak, written again to this repository's conventions. A phrase is 100 frames of 20 ms
  (a gain, a pitch or none, ten reflection coefficients: five words a frame); the decoder ticks at
  8 kHz: a 32-sample pulse at the frame's pitch or noise, times the gain, through a lattice of ten
  stages whose coefficients move a 32nd of their way a tick, held between ticks and rounded by a
  one-pole. Trig and Pitch CV in; Phrase, Speed, Pitch, Loop, Level. Phrase sends another phrase's 500
  words to the instance (`g1rom.bank_param`); 16 places, past the last phrase built the last.
  **A tick's work is eight jobs, one a sample** (the frame, the coefficients in two halves, the pitch,
  the excitation, the lattice in two halves, five idle), so the dearest sample is 142 cycles where
  the tick done at once was 460; 469 words of code; 615 X words an instance, two a DSP. Two changes
  to the first one: a Trig starts the noise from its beginning (a phrase sounds the same each time),
  and the frame's phase turns a hair below 1, so a frame is 160 ticks and not 161 at Speed 64.
  Three phrases in `modules/speak/phrases.json`, computed by `make_phrases.py` from formant tables
  (the five vowels, a wow, four syllables of hiss and vowel): no recording in the repository. A
  phrase file of one's own through `G1MODS_SPEAK_PHRASES` (`.spk` files from NM 3.03 Dirty's
  encoder). `check_speak.py`, 15 cases against the decoder in floats (`model.py`), the recording
  laid over the model's: correlation 1.0000 for the voiced phrases and 0.9996 for the one with
  noise, level 0.998; Speed and Pitch at twice and half, the Pitch CV an octave within a cent, Loop,
  Level, no Trig, a Phrase past the last, a Phrase changed while the patch runs, a second Trig.
  Against the original in NM 3.03 Dirty on its own three phrases (which are not here): the same
  level (1.000), and the frames that sound fit the original's with a median correlation of 0.996 to
  0.999 (the noise's frames do not: its sequence starts elsewhere now).

- [Modules] zombieFredrik, Claude: **Wave, a wavetable oscillator (frame16's variant 6).** From NM
  3.03 Dirty's Wave, written again to this repository's conventions. A bank is eight waves of 256
  eight-bit samples; the output is between two samples of each of two waves and between the waves.
  Wave picks the wave, Position and its CV scan all eight in a circle, a second CV steps whole waves;
  Bank sends another bank's 688 words to the instance (`g1rom.bank_param`, its first user), in every
  voice, when the knob moves and when a patch is linked. Master, Position CV and Wave CV in; Pitch,
  Fine, Wave, Position, CV amount, Level, Bank (16 places; past the last bank built, the last).
  Seven banks in `modules/wave/banks.json`: "basic", computed by `make_bank.py` (a sine, a triangle,
  three sawtooths, a square, two pulses), and six cut from Adventure Kid Waveforms (CC0; the notice
  in the module's `LICENSE`). A bank file of one's own through `G1MODS_WAVE_BANKS` (`make_bank.py`
  makes one from folders of 256-byte waves), outside the repository. 154 cycles, 130 words of code;
  a voice takes 714 X words, half of what a DSP has, so two voices a DSP and eight in all; the banks
  are 14.4 KB of the build. A sample is read as half the word: the step between two samples or two
  waves never clips (the first Wave's did where two waves were more than a full swing apart).
  `check_wave.py`, 34 cases against a model worked out from the bank file, each wave's first twelve
  harmonics within 0.5 % of the model's largest (0.19 % here): the note, Pitch, Fine, nothing in
  Master; every bank's first and last wave; Wave, Position, both CVs through a Constant; Level; a
  Bank past the last; Bank changed while the note sounds (the new bank's wave 0.5 ms after the first
  changed sample in G1-Emu, the note not interrupted); sixteen voices asked for, eight given. Against
  the original in NM 3.03 Dirty with its own eleven banks: the first eight harmonics within 0.01 dB
  at six settings, and off by up to 15 dB at two where the original clipped between two far waves.

- [Builder] zombieFredrik, Claude: **a parameter that sends a bank: `g1rom.bank_param`.** An audio
  type's parameter wrote one X word; a module that carries a wavetable or a phrase with the instance
  needs a knob that sends hundreds. `bank_param(name, x_word, rows)`: the value picks a row of 24-bit
  words, kept three bytes a word where the build keeps what is only read, and its routine
  (`bank_routine`) sends them to the module's audio X words, each with its own address as the OS's
  one-word write does (`$BF`, `$B5`), so nothing written in between can misplace the rest. `audio_type`
  lets such a parameter's X word lie past the initial words (the OS fills the bank through the routine
  when it links the patch). No module uses it yet: `all` built before and after is the same file
  (sha256 e6d2b133...). NOTES.md, "A bank for an audio module".

- [Modules] zombieFredrik, Claude: **Reverb, a large reverb for the common area (frame16's variant 5)**,
  the reverb of Mutable Instruments' Clouds (Emilie Gillet; MIT, its notice in the module's `LICENSE`)
  as NM 3.03 Dirty has it, written again: four diffusers, then a loop of two tanks (a low-pass, two
  allpasses and a delay each) that feed each other, the first diffuser and tank 2's delay read at
  places that two slow waves move. In L, In R, Mod 1, Mod 2; Left, Right; Size, Decay, Bright, Diff,
  Mix, Mod. Ten lines, 2,125 words: seven in X after the module's 63 words by name, three in Y, the
  first audio type with Y words. The network is four slow jobs, one a sample, and a wait of 0 to 15
  samples (Size: the lines run at 24 kHz down to 5 kHz); the wet sound is smoothed and mixed every
  sample. 150 cycles on its dearest sample, 393 words of code, 893 of X and 1,295 of Y. Unlike NM
  3.03 Dirty's: the lines are 0.78 of its (with its 1,425 words of X an Organ's voice beside it was
  refused: NOTES.md, "An audio type's Y words"), and the waves are 0.5 and 0.3 Hz, as its notes said
  and its code did not (1 and 0.6 Hz). Checked: `modules/reverb/check_reverb.py`, seventeen checks,
  with the network written once more in floating point and held against the recording of what went
  in: at Mix 0 the input itself; at Mix 127 left and right are the model's by 1.00000 at Size 32, 0
  and 127, Decay 60 and 120, Bright 30, Diff 20, with a Constant in Mod 1 or Mod 2, and with Mod at
  127 once the two waves' places are found from the sound (over 3 s); the tail falls 60 dB in 0.99,
  2.04 and 10.34 s at Decay 60, 90 and 120; no key gives nothing; with every knob at 127 the tail
  falls and no level stays; eight voices of an Organ, a Rotary and the Reverb are granted. NM 3.03
  Dirty's own Reverb, given the same burst, is the same model with its lines by 1.00000 too. The
  patch plays on the 3.03b image and with the OS packed; a module added to the voice area while it
  plays leaves the next burst's reverb as the one before. Not judged by ear yet.
- [Tools] zombieFredrik, Claude: **`audio_type` gives a type Y words** (`y_init`, `y_words`): the
  descriptor's `+$12` and the Y data's pointer in `+$24`; the code finds them at `r4` and leaves `r4`
  past them. Checked: the rack ROM's and the 3.03b's `all` are the same bytes as before (no module
  asked for Y); a trial type of two Y words gave Out L a half of Out R exactly (Y[0] from the Y data,
  Y[1] written and read) with the 2Output after it playing; 1,440 Y words load, 1,472 do not.
  NOTES.md, "An audio type's Y words".
- [Modules] zombieFredrik, Claude: two texts put right: the Source's Prob CV adds two knob steps a unit
  (its source's header said four), and the ChipArp's note CVs a semitone a unit (its `module.json` said
  half). The Divider's test measures the same sum on its Rot CV: two turns a unit. No code changes.
- [Modules] zombieFredrik, Claude: **Divider, a rotating clock divider with two rows of buttons (frame40's
  variant 1), control rate**, from NM 3.03 Dirty (its type 126), written again for this format. Sixteen
  counters, /1 to /16; a row's button marks a division and the row's gate is any marked division firing;
  Rot (with a CV, two turns a unit) turns the divisions under the buttons within the Span lowest; Logic
  is AND, OR, XOR or their inverses of the two gates; Val is the same on the single divisions as a level
  (/1 half the high, /2 a quarter...); Rst is beat 0. A clock's edge is worked out over four ticks (the
  counters, row A, row B, the logic and Val), so its dearest tick is 263 cycles where one tick for all of
  it was about 590; the gates rise three ticks (12 samples) after the clock, together, and fall with it.
  533 words, 77 of X. Checked: `modules/divider/check_divider.py`, 21 cases against a model of it (one
  and several buttons a row, five settings of Rot and Span, the CV, the six kinds of Logic, Val for three
  of them within 0.002 of the high, the gates' edges, a row's gate into Rst, the LEDs).
- [Frames] zombieFredrik, Claude: **frame40 (type 119), a frame for up to forty parameters**: the
  frame16's stub with forty, on the last free type number (a placeholder on the lab branch, as 109 and
  116 are). For modules with rows of buttons or steps, which the editor wants as parameters of their own;
  the Divider is its first. NOTES.md, "A third frame, forty parameters, and work spread over ticks".
  Checked: `all` builds with three frames; the Divider's test plays a variant of it.
- [Modules] zombieFredrik, Claude: **Source, a looping shift register with its values shaped (frame16's
  variant 4), control rate**, from NM 3.03 Dirty (its type 101), written again for this format. A 16-bit
  register moved on every clock; the new bit is the one leaving a loop of Length steps, the Data input
  or the two XORed (Mode), flipped by a coin (Prob: 0 a locked loop, 64 chance, 127 the loop inverted;
  with a CV). X1 is the newest 8 bits as a level and X2 the 8 older, both shaped by Bias (where the values
  fall, with a CV) and Spread (gathered at the middle or pushed to the ends) and cut to 3-8 bits (Bits);
  Smooth is X1 through a slew, Gate the newest bit while the clock is high; eight LEDs. Beside the Turing
  Machine (type 124, eight gates) this one has the shaping, the second byte, the slew and the data input.
  349 cycles on its dearest tick (a clock's edge), 259 words, 37 of X. Checked:
  `modules/source/check_source.py`, 22 cases (loops of 3, 8 and 16, the bits moving, Prob 0, 64 and 127,
  X2 eight clocks behind, the gate, Bits 3, six settings of Bias and Spread within 0.03 of a byte's step
  of the formula, the slew at 0.635 after 256 ticks, both data modes, Rst, both CVs, the LEDs); and
  against the original in NM 3.03 Dirty's image: X1, Smooth and Gate level for level in six settings, X2
  after its first eight clocks.
- [Modules] zombieFredrik, Claude: **ChipArp, the home computers' arpeggio (frame16's variant 3), control
  rate**, from NM 3.03 Dirty (its type 60), written again for this format. A chord of two to four notes
  (Note 1-4, semitones, 64 = the note itself) played in turn, then again one or two octaves up (Oct).
  On its own Rate is steps a second (50: a PAL frame); with a clock every edge steps and Rate is steps a
  clock, 1 to 8, spread over the period last measured. Rst goes back to Note 1; two CV inputs add to
  Notes 2 and 3 while they sound; Trig is high for the first half of a step; four LEDs show the note.
  The parameters arrive as the words the code wants (the 68k: steps, semitones, the octaves' limit), the
  step is a note and an octave's offset (no division), and the pitch follows a note knob at once. 231
  cycles on its dearest tick, 165 words, 28 of X. Checked: `modules/chiparp/check_chiparp.py`, 17 cases
  (the notes, a step's length at Rate 50 and 100 within 4 samples, Trig's half, Steps, Oct, the note
  knobs, Rate 0, 1, 3 and 8 steps a clock within a tick of even, Rst, Clk and Rst together, both CVs, the
  LEDs' bits in the OS's meter messages); and against the original in NM 3.03 Dirty's image, the same
  notes and lengths step for step in 14 settings, free running and clocked.
- [Builder] zombieFredrik, Claude: **`control_type` takes a frame's variant**, as `audio_type` does: an
  internal type gets the frame's number of parameters (its own first), one custom value and the
  record's size with them (NOTES.md, "A control-rate module as a frame's variant"). Until now a
  control-rate module could only be a variant as an alias of a type of its own. Checked: `all` without
  such a variant is the same image, byte for byte, as before the change.
- [Tests] zombieFredrik, Claude: **`check_triple.py`, Clean: the mean of three pitches.** At Pitch 76
  alone what is not a harmonic fell by 5.8 to 7.4 dB over nine builds (it depends on where the three
  oscillators stand when the note comes, and that moves with the build), against a limit of 6: one
  run in the suite failed by 0.2 dB with the module's code untouched. Now Pitch 74, 76 and 78, their
  mean against the same 6 dB: 8.6 here (9.2, 7.1, 9.4).

- [Modules] zombieFredrik, Claude: **Monk, a voice that sings vowels (frame8's variant 32), after
  MonkSynth's voice** (Jonathan Taylor; MIT, its notice in the module's `LICENSE`). MonkSynth adds a
  grain of three damped formant sines and some breath at every period of the note; here a strike at
  every period rings five resonators, the same sum without the grain's window. Its five vowels'
  formants and the Catmull-Rom curve through them as three tables of 33 points, Head (all three
  formants from 0.75 to 1.25), Breath (two resonators at 4950 and 3802 Hz), a Vowel input; the period
  a whole number of samples, so the pitch goes in steps as MonkSynth's does and nothing folds. Master
  and Vowel in; Vowel, Vowel CV, Head, Breath, Pitch, Fine, Level. No glide, vibrato or envelope:
  other modules' work. The formants' coefficients are eight slow jobs, one a sample; the period is 1 /
  the step by Newton's rule, no division. 134 cycles, 264 words of code, 55 of X and the tables' 99.
  `check_monk.py`: fifteen cases, each harmonic that counts against what five such resonators give
  (within 0.5 %), and the period: the patch, Vowel's five places, Head's and Breath's ends, the
  Vowel input, Pitch, Fine, Level, nothing in Master.

- [Frames] zombieFredrik, Claude: **a patch could hang the synth: a variant's subtype in a patch's
  second packet.** A patch in packets is compiled at the end of its first; a subtype (section 91) in a
  later packet changed the instance's type and asked for the packet road's compile again (bits 4-7 of
  the change mask), which is for a slot that is not playing: in a patch with a common area it stopped
  in the middle of its uploads and the synth answered nothing more (NME: "Upload timeout at packet
  1"). Where the second packet begins decided it, so the same file played under a short name and hung
  under a long one. `scan` now calls the OS's compile for a live change (`$10B6AE`) in that case and
  leaves the mask alone (NOTES.md, "A slot that is compiled already"). Found with the Organ's voices
  into a Rotary in the common area; a TZFM or a Trio there did the same. Checked: the three patches
  that hung play at every length of name, the relinked module's and the voices' parameters are the
  patch's, `check_frame8.py`, the whole suite (44 tests: the five that fail on `main` for their own
  reasons, nothing else), and from NME on the 3.03b build the patch loads with its six voices and
  the synth goes on answering.

- [Modules] zombieFredrik, Claude: **Rotary, a rotary speaker (frame8's variant 31)**, the effect
  the Organ was built without. In is split at 800 Hz (one pole) into a horn and a drum; each half
  is written into a line of 64 samples and read back at a delay that swings with its rotor's sine
  (the pitch's rise and fall) and by a level that follows its cosine (the tremolo); the horn is read
  twice, from opposite sides, as Left and Right, the drum once. Speed is stop, slow or fast (0.8 and
  6.7 turns a second for the horn, 0.7 and 5.8 for the drum), a high level at Fast is fast whatever
  Speed says, and a rotor takes its time to change (the horn 0.37 s, the drum four times that);
  Rate, Accel, Doppler, Tremolo, Horn, Drum. The speeds, depths and times are those of the rotary in
  Felucca-Engines' WHEEL (MIT, its notice in the module's `LICENSE`), which has no delay line; this
  one is written new. A line is written twice, 64 apart, so a reader never meets its end; the
  rotors' work is eight slow jobs, one a sample (`bra r1`). 161 cycles, 261 words of code, 39 of X
  and the lines' 256. `check_rotary.py`: 15 checks (stopped it leaves the sound as it was; the
  tremolo's rate, depth and sides for horn and drum; the delay's swing, 11.7 and 5.3 samples for
  11.3 and 5.2, the pitch by 0.51 and 0.19 %; slow, Rate's ends; the change from slow to fast
  against 0.37 and 1.48 s; Fast; each half's share of a sine; silence).

- [Modules] zombieFredrik, Claude: **Trio, three chip oscillators that work on each other (frame8's
  variant 30), after the TRIO engine of Felucca-Engines** (MIT, its notice in the module's
  `LICENSE`). Its sixteen sets of waves and levels: saws, pulses, triangles, the saw ANDed with the
  triangle, the saw gated by the pulse, noise from a 24-bit shift register; Ring (oscillator 1 turned
  over for the second half of oscillator 3's cycle) and Sync (oscillator 2 restarted by oscillator
  1). Master and a PW input; Wave, Int2, Int3, Detune, PW, Pitch, Fine, Level. Without its filter
  (the G1 has filters) and without its band limiting (as Chip: the steps are the sound). At the full
  rate; each oscillator's wave is its own piece of code, reached by a branch through a register
  whose distance the Wave knob's routine writes (build.py reads the labels' places from the text).
  155 cycles as the OS is told (each oscillator's dearest wave; the sets measured in G1-Emu's
  profile are 123 to 145), 248 words of code, 26 of X: a Triple is 533. `check_trio.py`: 24 checks,
  each set's lines against what its waves give by their own rule (levels within 1 %, pitches within
  0.3 cents), the pulse's width by the knob and the input, Sync, Ring, noise, the knobs' ends. The
  test found Sync restarting oscillator 2 in the middle of its cycle; it now restarts at its start.

- [Modules] zombieFredrik, Claude: **Organ, a tonewheel organ's voice (frame16's variant 2), after the
  WHEEL engine of Felucca-Engines** (Leo Kuroshita, Hügelton Instruments; MIT, its notice in the
  module's `LICENSE`). Nine sine partials at the drawbars' footages (0.5, 1.5, 1, 2, 3, 4, 5, 6 and 8
  times the note; one above 6 kHz an octave lower), each a phase that runs on for ever and a parabola
  set right into a sine; nine drawbars of 0..8 at 3 dB a step, a percussion on the 4' or the 2 2/3'
  (normal, soft, slow), a key click, a gate. Master and Gate in; Pitch, Fine, Level. Its rotary effect
  and its drive are left out: on a G1 they belong after the voices are mixed. The first module that is
  a variant of frame16 (fourteen parameters). 81 cycles on its dearest sample (76 on average in
  G1-Emu's profile), 303 words of code, 65 of X: the partials are worked out at 24 kHz, three a
  sample in turns, and the slow work is eighteen jobs, one a turn, each naming the next by its
  distance; the code goes to it by a branch through a register (`bra r2`), which `g1rom.cycles` now
  follows to the labels the line names after `@to`. `check_organ.py`: fifteen checks against what the
  module says it does (each partial's level within 0.8 % and its pitch within 0.03 cents, its
  harmonics 64 dB under it, the drawbar's steps, the fold at C7, the six percussions' level and time,
  the click, the gate, Pitch, Fine, Level, silence without a note).
- [Frames] zombieFredrik, Claude: **a patch could hang the synth: a variant's subtype in a patch's
  second packet.** A patch in packets is compiled at the end of its first; a subtype (section 91) in a
  later packet changed the instance's type and asked for the packet road's compile again (bits 4-7 of
  the change mask), which is for a slot that is not playing: in some patches it stopped in the middle
  of its uploads and the synth answered nothing more (NME: "Upload timeout at packet 1"). Where the
  second packet begins decided it, so the same file played under one name and hung under another.
  `scan` now calls the OS's compile for a live change (`$10B6AE`) in that case and leaves the mask
  alone (NOTES.md, "A slot that is compiled already"). Found on a later branch, with a module in the
  common area. `check_frame8.py` has the case now: `relink.pch` (a TZFM as the voice, sent to the
  common area, a Fold there; two packets) under names of 1 to 16 letters plays the same under all;
  before the fix it was silent under a name of two letters. Checked here with `check_frame8.py`; the
  whole suite was run with the fix on that later branch (44 tests: the five that fail on `main` for
  their own reasons, nothing else).

## 2026-12-08

- [Modules] zombieFredrik, Claude: **Hat9's turn T does one thing at a time: 98 cycles on its dearest
  sample where 104.** The next word of samples was fetched by the sample that needed it (the dearest
  sample: a new sample, a new word and the pulse at once); turn T now fetches it when the word being
  played is at its end, and on a turn does one of three things: that, or the next level, or the level
  and the envelope moving. Its dearest sample is now a strike's. The test's model does the same and
  every sample still agrees (eleven cases).
- [Modules] zombieFredrik, Claude: **the drums' turns put in a cheaper order: Kick8 110, Kick9 103, Hat8
  87, Snare9 115 cycles** (they were 114, 114, 90 and 119). Nothing computed differently; what a module
  is charged is its dearest way from word 0 to its end, and three things on that way are a matter of
  order: (1) the way in: the chain of tests after word 0 costs 10, 14, 19 or 19 cycles depending on the
  turn, so the dearest turn should be the first test's (Kick9: its VCA's turn had the dearest way);
  (2) the way out: every turn but the last written ends in a branch to the end, 4 cycles, so the dearest
  turn should be the last written (Kick8's resonator, Hat8's VCA), and within a turn the common arm
  should be the one that falls through (Kick9's pulse arm now stands before its turn); (3) slow jobs
  that take turns should be of a size, and the largest have the shortest way in (Snare9: the coupling
  moved from the decays' job to the one-poles'). Each module's test passes as before (20, 21, 17 and 19
  cases). `turns.py` and `sections.py` (kept with the generators, outside this repository) print a
  module's turns and parts with their costs.
- [Modules] zombieFredrik, Claude: **Kick8 and Snare8 hold their output: 114 and 112 cycles where 119 and
  117.** They stepped to each of the model's values in four equal parts, which cost every sample a read,
  an addition and a write more than holding it; Hat8, Kick9 and Snare9 already held. What a held value
  folds over lies 24 kHz up for a bass drum's wave (inaudible), and for the snare is the kind of top its
  noise has anyway. Their tests' models hold too; both pass (20 cases each).
- [Modules] zombieFredrik, Claude: **Hat9 (frame8's variant 29): a closed and an open hi-hat as two-bit
  samples in the module's own X data, played as pulses.** Fredrik's question, with a TR-909 hi-hat ROM in
  hand: how few bits and how low a rate does a hat bear? By ear and by measure: at one bit the loudness
  repeats (an echo); at two bits it does not; a rate of 8 kHz played as held values loses the top (10 %
  of the energy over 6 kHz where the recording has 77 %), played as short pulses it keeps it (88 %). So:
  a recording is made flat by its own level, thinned by plain dropping, cut to two bits (twelve a word),
  and played as pulses of Bright's length, with its level curve (a word every 256 samples, through a
  low-pass) put back and a decay of ours on top. Trig, Accent, and Open, which picks the open recording
  at the strike; Tune is the playing rate. **A module can hold this much**: tried first with Hat8 given
  600, 1000 and 1300 words more of X data (it plays; with 1500 more the patch is silent: a DSP's X for a
  patch is about 1440 words). Hat9's bank is 1,090 words; its code 155. The bank is what the build is
  given: this repository's `bank.json` is made of its own Hat8 (`make_bank.py`, from two WAVs or a raw
  file); one of anything else is named by `G1MODS_HAT9_BANK` and stays out of the repository.
  `check_hat9.py` compares every output sample with the player written in the DSP's arithmetic: over
  the 3,072 and 9,216 samples of the two recordings every sign is the bank's (the data arrives as it was
  written) and every size the model's within the output's steps; eleven cases and the knobs. It also
  shows the way out of the synth: 0.4951 of a module's output (half, by the output module's 127 of
  128), in steps of 32 of 24 bits. 58 cycles a sample on average and 104 on its dearest: it was 123
  as first written (a strike, or a sample that needed a new word and a new level at once), and what need
  not happen at once now waits a turn (a strike's pointers and rate; a level's fetching), with the
  sample's own state read through the pointer. `drumgen.py`: a word's
  address (`{&NAME}`), words reached from a pointer (`follow=`), and a tail by a count for data past 63
  words.
- [Modules] zombieFredrik, Claude: **Kick, Snare and Hat are Kick8, Snare8 and Hat8** (Fredrik: if the
  909's is Kick9, the 808's is Kick8). Their folders, files, names in NME and in each other's texts; the
  variants' numbers (24, 25, 26) stay, so a patch made with the old names is the same patch. Their full
  names say "808 kind" as the others say "909 kind". The entries under this one keep the names they were
  written with. **Hat8's accent is the others'**: a plain strike is 0.6 of a full one (it was Plaits' 0.3,
  which left a hat without an accent at a third of its level and made an accent row lift the hat twice as
  much as the drums); a full accent is now 1.67 times a plain strike on it, as on Kick8 (1.7) and Snare8
  (1.8). The five drums' tests pass after it (20, 20, 17, 21 and 19 cases), `check_nme_data.py` too.
- [Modules] zombieFredrik, Claude: **Snare9 (frame8's variant 28): a snare drum of the TR-909's kind, 119
  cycles.** From Plaits' SyntheticSnareDrum (MIT; its notice in the module's `LICENSE`), which takes its
  mode ratio (1.47), the oscillators' coupling and the noise's filters and held envelope from the 909's
  schematics. Trig, Accent, Pitch; Tune, Decay, Snappy, Punch, Accent, Level. Built as the Snare is: the
  model at 24 kHz in four turns, the fourth a strike or one of four slow jobs (the pitch; the envelopes'
  decays, which Punch and Snappy move as Plaits has them, and the coupling; the two one-poles' factors;
  the noise's low-pass with its one division), the output held. The oscillators' phases are kept as half
  the turn, so the coupling's threshold and the mirrored turn-back fit a word; the waveshaper
  2 t / (1 + |t|) is a polynomial of the fourth degree (within 0.05 of it: no division for it). In
  floats the model at 24 kHz without the noise is Plaits' at 48 kHz within 1 % in level and decay; with
  it the levels agree within 5 % (the noise at Plaits' own level: what the rate cuts above 12 kHz and
  what it folds roughly cancel). Ours and not Plaits': that polynomial, Snappy as it is, one-poles as
  1 - exp(-w), a plain strike 0.6 of a full one, the noise's low-pass no higher than 7.2 kHz. New 68k
  words (the hold's length; a table read from its other end, so one square-root table gives both of
  Snappy's levels) were assembled with the cross assembler. `drumgen.py` can now lay a module's data out
  in another order than its code's. `check_snare9.py`: nineteen cases; without the noise within 8 % of
  the model (they are within 2 %), with it the levels within 20 % (within 5 %). Measured in the bench:
  104.4 cycles a sample on average, 119 told to the OS; 415 words of code, 84 of X.
- [Modules] zombieFredrik, Claude: **Kick9 (frame8's variant 27): a bass drum of the TR-909's kind, 114
  cycles.** Fredrik, with the three 808 drums playing: rather the 909. From Plaits' SyntheticBassDrum (MIT,
  "inadvertently 909-ish" in its author's words; its notice in the module's `LICENSE`): an oscillator
  whose pitch an envelope pulls (Punch, Bend), a VCA that bends one side of the wave (3 s / (2 + |s|), a
  division of 14 steps on the gain), a click (a slope through a resonant low-pass at 5 kHz) and a breath
  of noise, a tone filter. Trig, Accent, Pitch as the Kick; Tune, Decay, Tone, Punch, Bend, Dirt, Accent,
  Level (all eight of a frame8's parameters). Built as the Kick is, the model at 24 kHz in four turns, the
  output held as the Hat's (what that folds over is 50 dB under a wave this low). The sine is a
  polynomial of the phase's triangle (t (1.5706 - 0.6432 t^2 + 0.0727 t^4)); the phase wraps in a1. In
  floats the model at 24 kHz is Plaits' at 48 kHz in level, pitch and decay within a few per cent; its
  click is softer (the first 3 ms peak 0.62 where 0.76). Ours and not Plaits': the dirty wave is the
  triangle (no second division), the attack noise is about 0 and has no high-pass, a plain strike is 0.6
  of a full one where Plaits' is 0.3 (the VCA's bend is the sound, so a strike without an accent has to
  reach it). `check_kick9.py`: twenty-one cases against the model in floats, each figure within 8 %
  (they are within 4 %). Measured in the bench: 101.4 cycles a sample on average, 114 told to the OS; 300
  words of code, 63 of X. The Kick's Tune and Tone tables are this one's too (`put_once`).
- [Modules] zombieFredrik, Claude: **Hat (frame8's variant 26): a hi-hat after the TR-808's circuit, 90
  cycles.** From Plaits' 808 hi-hat (MIT, its notice in the module's `LICENSE`): six square oscillators, a
  resonant band-pass, the swing VCA (x / (1 + |x|), a division of 14 steps) and a high-pass; not its
  sustain mode. Trig and Accent inputs as the Kick's, and **an Open input** in place of Pitch: it moves
  the envelope's decay from Decay's to the longest, so a sequencer's second row gives closed and open hats
  from one module, the open one choked when the gate ends. Tune, Decay, Tone, Noise, Accent, Level. Built
  as the Kick is (the model at 24 kHz, a quarter of its step each sample, each turn's words through r2),
  with two differences: **the output is held** for the model's four samples and not stepped, which leaves
  what the rate folds over above 12 kHz in the sound (a hat's top lives there; in floats a quarter of the
  hat's energy at Tone's top is over 12 kHz, which a model at 24 kHz cannot have), and **every coefficient
  is the 68k's**: Tune's routine writes the six oscillators' steps (the Kick's Tune table by each ratio:
  `lsr.l #6 / mulu.w / lsr.l #8 / lsr.l #1`, assembled with the cross assembler), Tone's writes the two
  filters' five words from four tables, so the DSP has no slow job. An oscillator is a phase that wraps
  and `add y1,b ifmi`: five cycles. Ours and not Plaits': the Open input; Noise is plain noise where
  Plaits' is noise at a clock. `check_hat.py`: fifteen cases against the model in floats (the oscillators
  run free, so levels and zero crossings are compared, within 20 % and 15 %; they are within 10 %).
  Measured in the bench: 78.4 cycles a sample on average, 90 told to the OS. 208 words of code, 45 of X.
  Kick, Snare and Hat together: 326 cycles, 42 % of a DSP.
- [NME data] zombieFredrik, Claude: **the Kick's and the Snare's knobs start to the right of the module's
  name.** Their first label (Tune, at x 12) lay under the name in NME, as Fredrik saw on the panel: the
  Kick's seven knobs now go from x 42 in steps of 31, the Snare's six from 46 in steps of 35. Checked by
  the layout's figures only (the last knob ends at 249 of 255); seen in NME by Fredrik after this.
- [Modules] zombieFredrik, Claude: **Snare (frame8's variant 25): a snare drum after the TR-808's circuit,
  117 cycles.** From Plaits' AnalogSnareDrum (MIT, its notice in the module's `LICENSE`): the first two of
  its modes (the 808's), not its sustain mode. Trig, Accent and Pitch inputs as the Kick; Tune, Decay,
  Tone, Snappy, Accent, Level. Built as the Kick is: the model at 24 kHz, a quarter of its step each sample
  (the pulse and the first mode; Trig, the second mode, the shell's sum and the noise's source; the
  shell's soft clip, the noise's band-pass and the mix; a strike or a slow job), each turn's words read
  through r2. New here: **the fourth turn runs one of four slow jobs in turn** (the pitch and Tone's gains;
  each mode's coefficients, a division of 20 steps each; the noise filter's three coefficients and the
  pulse's leak), so what only follows a knob or the Pitch input is worked out every fourth model step
  (0.17 ms) and costs a quarter. The noise filter's g, r + g and h are polynomials in the pitch, fitted to
  the exact ones within 0.7 %, so that turn has no division. What Plaits' constants are a sample at
  48 kHz is kept as areas at 24 kHz (the pulse's tail, the spike it leaves past its low-pass): without the
  noise the model at 24 kHz is the one at 48 kHz within 0.5 %. Ours and not Plaits': the accent reaches
  the noise's envelope too (on the 808 the accent raises the whole drum), the noise envelope's decay
  does not depend on Snappy, and a mode's g is pi f and not its tangent (flat by up to 1.6 % at 840 Hz).
  79 X words, so its streams past word 63 are reached from r2 and the tail is two `lua`. The builder has
  `put_once` (read-only data more than one module asks for is stored once): the Kick's and the Snare's
  Tune are one table. `check_snare.py`: twenty cases against the model in floats; without the noise each
  figure within 6 % (they are within 1 %), with it the levels within 20 % (the module's noise generator is
  not where the model's is). Measured in the bench: 107.8 cycles a sample on average, 117
  told to the OS; 377 words of code. Also: the Kick's `about` no longer says 96 kHz.
- [Modules] zombieFredrik, Claude: **the Kick's turns through a pointer: 119 cycles where it was 185** (and 490 at
  96 kHz), 260 words of code where it was 306, 53 X words where it was 69. Four things, none of them the
  model's: (1) each turn's X words lie in the order the turn meets them and are read through r2 with
  post-increment, most of them as the parallel move of an instruction that computes, so they cost no cycle
  of their own (a displaced move is 2); a word another turn owns is still read by its displacement.
  (2) The diode's two divisions are of 12 steps and the damping's of 20, where all three were of 24: the
  diode only shapes the strike (11 bits of it are within 0.1 % of the curve), the damping needs its bits at
  long decays and high pitches. The carry a division wants clear is left clear by the addition before it, so
  the `andi #$fe,ccr` (3 cycles) is gone. (3) Trig is looked at once a model step, in the turn that then
  starts the pulses, where every sample looked and left a note: a trigger must last four samples now
  (42 us). (4) 2^octaves is the cubic and a shift by a register (`asl b1,a,a`), where it was a table of
  eleven words. Also: the turns' tests are ordered so the dearest turn has the cheapest way in, the two
  arms that only run while a pulse decays are out of line, and the tail is one `lua`. `check_kick.py`: the
  nineteen cases within 1 % of the model, as before; measured in the bench 98.9 cycles a sample on
  average. The turns are 77 to 104 if every instruction ran, 31 on top every sample.
- [Modules] zombieFredrik, Claude: **the Kick at a quarter of the rate, in four turns: 185 cycles where it was
  490.** The same circuit model (Plaits' 808 bass drum), run at 24 kHz and a quarter of its step each sample:
  a module's cost is its dearest sample, so the step is cut in four parts that take turns (the pulse and
  its diode; the FM pulse and the pitch's pulls; the resonator; the tone filter, a trigger waiting and the
  Pitch input), and the output goes to each new value in four equal steps. Every sample only looks at Trig,
  takes its turn and steps the output. Each of the three divisions is in a turn of its own. At 24 kHz the
  states no longer need 48 bits (the fixed-point model with 24-bit states is the 48-bit one to three
  digits), and the level the model loses at that rate (17 %) is given back to the strike. Fredrik's word:
  it need not be an exact 808, rather a lower rate, and all three drums in one DSP. A patch of his with the
  Kick, a Chip and an OscC was over a DSP's cycles; it is 498 of 780 now. `check_kick.py` compares the
  nineteen cases with the model at 24 kHz, its output stepped up as the module's is: all within 1 %.
  Measured in the bench: 133.5 cycles a sample on average, 185 told to the OS (the turns are 105 to 129,
  with what every sample does on top). Not done: the constants read through a pointer, and the diode's
  divisions as something cheaper, which would bring it to about 150.
- [NME data] zombieFredrik, Claude: **a module's load in NME is worked out, not written** (`make_nme_data.py`,
  `with_load`): the `cycles` of each entry (per cent of a DSP) comes from the module's code as the OS is told
  it (`g1rom.cycles`; control-rate code a quarter, as NME's figures count Clavia's; 7.82 cycles a per cent,
  from the OscC's). The written figures were guesses and far too low for audio modules (Kick 4.5, Acid 4.0,
  Circles 5.0, Chip 2.5): now Kick 62.7, Triple 68.2, Circles 64.8, Acid 39.9, Osc String 29.5, Chip 28.1,
  CSaw 27.5, Byte 20.7, Fold 11.3. Why it matters: Fredrik's patch in G1-Emu (Kick, Chip, two sequencers)
  stopped altogether when an OscC was added. Nothing had crashed: Kick 490 + Chip 220 + OscC 39 + two
  outputs is 771 cycles with the sequencers on top, over a DSP's 780, and a patch over the budget gets no
  voice, so its sequencers stop too. Reproduced in the bench: silent with all three, playing with any one
  of them taken out. The meter said 12 %. `check_nme_data.py` passes.
- [Tests] zombieFredrik, Claude: **the bench was compiled against another NME tree than the one beside it**
  (`NME_DIR` in our build pointed at an older NME without variants, not at `../Nomad2026`), so it sent a
  variant as its frame and never ran NME's own serialiser on one. With the bench on the right tree
  `check_chip.py`, `check_cz.py`, `check_triple.py`, `check_swarm.py` and `check_byte.py` failed: NME wrote a
  variant's parameter at the width of its own maximum (3 bits for 0-7) where the frame's are 7 bits, and
  the OS answered "stream execute error" (or, for Byte, took other values). Fixed in NME (branch
  `more-modules` of the fork, 52cd5c0: a variant's parameters travel at its frame's width, with a test);
  the five pass again, and `chip.pch` goes up from NME itself in G1-Emu. **`more-modules` as pushed here
  needs that NME commit**: "a variant's parameter can have a maximum of its own" was said to need only data.
- [Modules] zombieFredrik, Claude: **the Kick's accent only adds.** A strike is always a plain strike (the
  model's accent 0.3); the Accent input, read at the trigger, adds the Accent knob's share of the rest, a
  full control level being all of it. With nothing at the input the knob does nothing, as on the 808. It was
  the knob as the plain strike's strength with the input on top, which at a knob of 100 left an accent 15 %:
  Fredrik, playing it from a sequencer's second row in the emulator, found it confusing. `check_kick.py`:
  a full accent peaks 1.75 times a plain strike; the knob alone, or the input with the knob at 0, changes
  nothing; four settings of knob and input against the model.
- [Builder] zombieFredrik, Claude: **a module's cycles, as the OS is told them, are counted as the DSP spends
  them** (`g1rom.cycles`, for `audio_type` and `control_type`). They were the code's words and 4 a branch.
  Measured in G1-Emu (`G1_CYCPROF=0 G1_JITBLOCK=1`), an instruction is not one cycle a word: a move through
  a displacement, `x:(r3+$n)`, is 2, and with everything in X behind r3 a third of a module's words are such
  moves; a `lua` is 3, a branch 4, `andi` to the ccr 3, a `rep` 5 and what it repeats once a time. So a
  straight module was told too low (Acid: 215, and 312 measured, every sample; the Kick: 336, and 392 on
  average) and a module of many ways was told too high (Byte: 474 for sixteen formulas of which one
  runs). Now each instruction has its measured cost and the figure is the costliest way through the code
  (a branch's target or what follows it, whichever is dearer; a `jsr` with the library's routine): Acid
  312, Kick 489, Swarm 245, CSaw 215, Circles 507 (its refresh, one sample in four), Triple 533, CZ 273,
  Chip 220, Byte 162, Osc String 227 (was 158), Envelope 102 (was 176). For fourteen audio modules the
  average measured in their own patch is at or under the new figure, and equal to it where every
  instruction runs every sample (Acid, TZFM, Swarm). `check_kick.py`, `check_acid.py`, `check_frame8.py`
  and `check_insert.py` pass with the new figures. Not changed: NME's own load meter (`cycles` in each
  `nme-modules.xml`), which is a figure of its own.
- [Modules] zombieFredrik, Claude: **the Kick has an Accent and a Pitch input.** Accent: what the input
  holds at the trigger is added to the knob (a full control level is the knob's whole range), so a
  sequencer's second row or a keyboard's velocity accents step by step. Pitch: moves Tune's pitch as a
  note does (a semitone is `$8000`), five octaves down to six up and at most 840 Hz: 2^octaves is a cubic
  for the fraction and a table of eleven whole octaves, on the DSP. The model scales its input by
  0.001 / f0 so that the strike is as loud at any pitch; here that product (g times the input) is made
  directly, pi / 2000 (1 + m) times the pulse, so no division follows the pitch. 296 words of code, 68 of
  X. `kick.pch` is a Keyboard into all three. `check_kick.py`: the eleven settings as before, and the
  Pitch input an octave up and down (Constants), the Accent input at a full and at half a level with the
  knob at 0 and at 40, and the patch itself at E3: against the model, all within 1 % and the pitch as
  counted.
- [Modules] zombieFredrik, Claude: **Kick, frame8's variant 24** (`modules/kick/`): a bass drum after the
  TR-808's circuit, new here (not from NM 3.03 Dirty), written after the "808 bass drum model, revisited" of
  Mutable Instruments' Plaits (`analog_bass_drum.h`, Emilie Gillet, MIT; its notice is in the module's
  `LICENSE`), without its sustain mode. Trig in, Out; Tune (half a semitone a step from E0), Decay (10 ms to
  a second), Tone, Punch (the strike's pitch rise), Bend (the drum pulling its own pitch), Accent, Level.
  In 24-bit fixed point at 96 kHz: everything linear at 1/16 of the model's levels, the resonator's states,
  the tone filter's and the retrigger pulse in 48 bits (a 24-bit state at 50 Hz stops moving long before
  the drum has rung out), the frequency as Hz / 3000, the damping 1 / (1 + q f) a division of 24 steps a
  sample as the diode's two are; the knobs' laws are tables the 68k looks up (`Build.put_flash`). 227 words
  of code, 44 of X. `check_kick.py` has the model in floats and compares eleven settings with it: peak,
  pitch, and the level 100, 300 and 600 ms after the strike are each within 1 % (6 % allowed), and without
  a note nothing comes out. Only a trigger input so far: no pitch input, and a trigger's level does not
  set the accent.
- [Lab] zombieFredrik, Claude: `tests/run_all.py` with `G1MODS_PACKOS=data G1MODS_PARAMS=shared
  G1_BOOTMS=4000`: 34 of 35 pass, and `check_erase.py` stopped on a Python error, in its own case of the
  store as Clavia has it: with the parameters' tables in the flash too the OS itself stops when it reads them
  during an erase (20,752 reads given the status, the display blank), and nothing was recorded, which the test
  took for a file it could not read. It now counts an empty recording as the fault showing; run again by
  itself with both flags it passes, the cases with the erases waiting as before.
- [Lab] zombieFredrik, Claude: **the parameters' routines shared** (`G1MODS_PARAMS=shared`, off by default:
  without it a build is what it was). `all` has 115 parameters, each with a routine of 50 to 100 bytes, and
  27 different transforms among them (38 parameters use the same one); a type's `+$04` differs from the next
  one's only in the routines it names. Shared, a transform's routine is in the package once and takes the X
  word in d1 (`write_x_law`, `write_audio_x_law`); a parameter is ten bytes, its X word and a jump
  (`shared_param`); a type's `+$04` is twelve bytes, the address of its table of routines and a jump to the
  one routine that looks the parameter up (`param_routines`); `+$00` is there once. The table is data and
  stays in the flash with `G1MODS_PACKOS=data`. **`all`: 44,702 bytes of package to 37,502; with the data in
  the flash 27,934 of RAM to 20,222** (`all+panel`: 30,034 to 22,322). Packed it is nearly the same
  (12,565 to 12,302): the packer had the repetition already. Checked in G1-Emu with both flags:
  `check_frame8.py`, `check_triple.py` (audio parameters with transforms) and `check_turing_machine.py`
  (a control type's) pass.
- [Lab] zombieFredrik, Claude: **the frames' type table lies at the top of the free RAM in a build without
  the panel functions** (`g1rom.set_table`, called by `patch_rom.py`; `$1E5000`, where it was before the
  variations took `$1D4000`-`$1E8000`). The package then has `$1C6000`-`$1E5000`, 126,976 bytes, where it has
  45,056 below the variations; with the panel functions the table is where it was. A patch stores no
  address: nothing else follows. Checked: `check_frame8.py` and `check_circles.py` without the panel,
  `check_panel.py` and `check_panel_frames.py` with it (`G1MODS_PACKOS=data`); `check_aliases.py` fails as
  before in the FlipFlop's "RS, Clk unplugged" and nowhere else.
- [Lab] zombieFredrik, Claude: `tests/run_all.py` with `G1MODS_PACKOS=data G1_BOOTMS=4000`, the erases
  waiting: **ALL OK, 35 tests** (`check_erase.py` among them; the Micro's skipped).
- [Lab] zombieFredrik, Claude: **data left in the flash, and the patch store's erase** (`G1MODS_PACKOS=data`).
  The store has an erase that waits for its end (`$1258FA` in the 3.03b, the format's) and one it starts and
  leaves running (`$1259E8`), called from 13 places when a store has to make room. While an erase runs the
  chip gives its status, not its contents, to every read; the OS guards the one read it does meanwhile (a
  record's: `$1271DA` suspends the erase and resumes it) and reads nothing else from the flash. A module's
  DSP words left there are read by the linker with no such guard. **The 13 calls are pointed at the erase
  that waits** (`ERASE_SITES`; the same argument): no erase is left running, so nothing of ours needs a
  guard, on either kind of chip. A store that makes room blocks for two erases where it blocked for one (its
  own write waited the first out already, with "Wait!" in the display). `tests/check_erase.py` shows it in
  G1-Emu with a flash whose erase takes 3 s, on the AMD's command set and on the Intel's: with the store as
  Clavia has it (`G1MODS_ERASE_WAITS=0`) a patch loaded while the second erase runs is silent, 524 reads of
  the OS's sectors answered with the status, and on the Intel a variant asked for 12 s later still is (that
  chip is modelled as giving its status until told to read the array: as recalled of its family, not
  checked in a datasheet); with the change every case plays as with no store and no such read happens. The
  patch stored that way is in the flash as it should be and loads after a new boot. The test needs a
  g1patchtest with a timed erase (a local change to G1-Emu: `g1flash.h`, off by default) and leaves itself
  out without it. Never on a real G1.
- [Lab] zombieFredrik, Claude: **two steps of it**: `G1MODS_PACKOS=1` is the OS packed and the whole package
  copied to RAM at boot (nothing read from the flash afterwards, as today: the room of the flash without
  sector 6, no RAM won; `check_frame8.py` passes); `G1MODS_PACKOS=data` also leaves the modules' data in the
  flash (the entry below was written with that as `1`; the suite passes with it).
- [Lab] zombieFredrik, Claude: **the OS stored packed, and the modules' data left in the flash**
  (`G1MODS_PACKOS=1`, lab only, off by default: a build without it is byte for byte what it was). The boot
  ROM copies what the flash holds at `$300020` to `$100000` and jumps there, checking nothing but the length,
  so the image can be a head (`tools/packos_head.s`, 44 bytes), the OS packed with `lz.py`, and a tail
  (`tools/packos_tail.s` and `unlz.m68k`) that unpacks it to `$100000`, clears RAM up to the bootstrap, puts
  the bootstrap there, clears itself and starts the OS (`tools/packos.py`). The OS in RAM is the plain one
  byte for byte. Clavia's 385,024 bytes become 145 KB: **248 KB of the six sectors an update erases are
  free, where 8 KB were.** In that layout the package lies unpacked at `$330000` and the bootstrap copies
  it to `$1C6000`, and what a module only has read (its DSP words, its X data, a library's words:
  `Build.put_flash`) stays in the flash from `$340000` and is read there. `all` with the twelve aliases:
  27,934 bytes in RAM and 16,768 in the flash, where the package was 44,702 in RAM; **`all+panel` builds
  again** (30,034 of the 45,056). Checked in G1-Emu with `G1MODS_PACKOS=1 G1_BOOTMS=4000`:
  **`tests/run_all.py`: ALL OK**, 34 tests, the four that did not pass on `more-modules` among them (the
  boot takes about a second longer: the bench's 1,500 ms is too short). Not for a real G1 as it is: data
  left in the flash is read without the guard the OS has around its own reads (an erase the store leaves
  running makes the chip unreadable; G1-Emu erases at once and cannot show it).
- [Modules] zombieFredrik, Claude: **Rings is Circles** (`modules/circles/`, frame8's variant 23 as before):
  Mutable Instruments asks that a module's name is not kept by another's work, and this one, a resonator in
  the manner of theirs and not from its code, had it. The folder, the files, the name in NME's data and in
  the two patches; a patch stores the frame's type and the subtype, not the name, so nothing made with it
  changes. `check_circles.py` passes as `check_rings.py` did.
- [Modules] zombieFredrik, Claude: **a `LICENSE` in each of our twelve modules' folders** (Fold, TZFM,
  StrikeFold, LPG, CSaw, Swarm, Byte, Acid, CZ, Triple, Chip, Rings): the MIT text their `module.json` names,
  and, for the six written after someone else's code, that work's own copyright line and licence text: Braids
  for CSaw, Swarm and Triple (Triple also has its table of intervals), Plaits for LPG's vactrol (Emilie Gillet,
  MIT), Open303 for Acid (Robin Schmidt, MIT), MAME's `upd933.cpp` for CZ (Devin Acker, BSD-3-Clause). They
  were credited in the sources and the descriptions, but the notices themselves were missing, and both
  licences ask for them wherever the work goes. All are GPL-compatible. No code changed.
- [Tests] zombieFredrik, Claude: **the whole suite on `more-modules`: 30 of 34 pass** (`EVALUATE.md` has the
  four). Two need `all+panel`, which no longer builds: the package has 354 bytes of RAM left in a build with
  frames. Two are `check_flipflop.py`'s "RS, Clk unplugged" (and its alias): Q high one control step before
  the recorded In. Reproduced on `main` fa1d4a8 by starting the patch's LFO low (its seventh parameter at 0
  or 127): there the case passes only because the LFO starts high. In this branch's `all` the LFO starts
  low by itself, the packed package being long enough to lie where the rack ROM's image gives the OS's RAM
  its first contents. Nothing changed for it: the test is main's, and so is the FlipFlop.

## 2026-12-07

- [Docs] zombieFredrik, Claude: `EVALUATE.md` has a section on the branch `more-modules`: the eight modules, what
  they showed about the frames and the builder, the room they take, and which of ours are not ported and why.
- [Modules] zombieFredrik, Claude: **Rings, frame8's variant 23** (`modules/rings/`): a modal resonator of
  16 partials (two poles each) from NM 3.03 Dirty, in the manner of Mutable Instruments' Rings: an exciter
  at In, the pitch from Master, Structure from a string to a bell, Brightness, Damping, Position, and CVs
  for three of them. One partial's coefficients are worked out every fourth sample; the 16 resonators run
  every sample. The first version read the coefficients from X and the state from Y in one instruction;
  here each partial is five words in a row (c, y1, r^2, y2, g) that r2 walks, the resonators written out:
  389 words of code, 128 of X. Checked in G1-Emu: `modules/rings/check_rings.py`, driven by a quiet saw an
  octave under the note (`drive.pch`), so that every second harmonic is on a partial: the partials stand
  32 to 44 dB above the harmonics between them; Pitch, Structure, Damping, Position, Level. Against the
  first version in its own build with the same drive, four settings: the same peaks and RMS, the
  harmonics within 50 dB of the strongest within 0.06 dB (0.8 dB where the output clips). Open, and the
  same in the first version: Brightness 0 leaves the upper partials 11 dB down where their gain's law
  says silent (not the CV: the same with it ignored).
- [Modules] zombieFredrik, Claude: **Chip, frame8's variant 22** (`modules/chip/`): a chip tune oscillator
  in eight modes, from NM 3.03 Dirty: the NES's and Game Boy's pulse at four duties, 4-bit waves (eight in
  X), the 15-bit shift register's noise with its short mode, the stepped triangle; the SID's pulse, its
  two combined waves (a guess at the mechanism, said so) and its 23-bit noise. 212 words of code, 100 of
  X. Checked in G1-Emu: `modules/chip/check_chip.py` (the duties to the per cent, the SID pulse's width,
  16 levels and 30 changes a period for the triangle, the short noise repeating every 93 steps, 256
  levels of SID noise; pitch, Fine, Level); against the first version in its own build, every mode at two
  shapes: the same peaks and the same RMS.
- [Modules] zombieFredrik, Claude: **Triple, frame8's variant 21** (`modules/triple/`): three oscillators of
  one shape, the second and third at an interval each from Braids' table of 65 (Mutable Instruments, MIT),
  from NM 3.03 Dirty. The pitches add as octaves, so the DSP works each increment out (a shift and a cubic
  for 2^f), three times; saw and square band-limited by a differentiated parabola when Clean is on. The
  largest of the ports: 433 words of code and 113 of X, the tables reached through r2. Checked in G1-Emu:
  `modules/triple/check_triple.py` (the note within 0.1 cent; each shape by its second and third
  harmonics; the intervals two octaves up, two down and the table's fifth; Level; Clean from -17 to -24
  dB); against the first version in its own build, 11 settings (every shape with and without Clean): the
  same peaks, the RMS within 0.5 %.
- [Modules] zombieFredrik, Claude: **CZ, frame8's variant 20** (`modules/cz/`): Casio's phase distortion
  after the uPD933 as MAME has it (Devin Acker, BSD-3), from NM 3.03 Dirty: a cosine read through a bent
  phase, seven waves (two taking turns a period each), six windows, DCW with a CV; a slave oscillator. 256
  words. Checked in G1-Emu: `modules/cz/check_cz.py` (a sine at DCW 0 for every wave; at DCW 127 a saw
  and a square within 3 dB of 1/k; the Reso wave's strongest harmonic at 1 + 16 DCW; Wave B an octave
  under; the windows' power; pitch, Fine, Level); against the first version in its own build, 17 settings
  (every wave, Wave B, every window): the same peaks, the RMS within 0.2 %.
- [Tools] zombieFredrik, Claude: **a variant's parameter may have a maximum of its own** (`audio_type`): the
  rule was 0-127 for every parameter of a frame's variant; what a frame asks is that a patch carries each
  as 7 bits, and a parameter's maximum is in its table as any type's (the aliases showed it: a FlipFlop's
  Type as a variant). So a selector is a selector: CZ's waves and window, Byte's Formula (0-15), Rate
  (0-7) and B (0-15), which were shifted down from 0-127 a few hours ago, and Swarm's Clean (0 or 1).
  Checked: `check_byte.py`, `check_cz.py`, `check_swarm.py`, `tests/check_nme_data.py` (the OS's maxima
  against NME's for every variant).
- [Modules] zombieFredrik, Claude: **Acid, frame8's variant 19** (`modules/acid/`): the TB-303's filter after
  Open303's TeeBeeFilter (Robin Schmidt, MIT), from NM 3.03 Dirty: four coupled stages with a highpass in
  the feedback, the cutoff and the resonance turned into the ladder's coefficients on the DSP every sample
  (a 2^x, a division of 24 steps, a polynomial of the fifth order). 215 words, no branch; its 31 constants
  in X, named in `build.py`. The resonance's curve, which the first version had as a 68k routine, is three
  multiplies on the DSP here. Checked in G1-Emu: `modules/acid/check_acid.py`, the filter's gain taken as
  output 1 against the dry saw on output 2 (the resonance lifts the harmonic at 100 Hz * 2^(7.644 Cutoff /
  127) by 18 to 29 dB at three cutoffs; KBT 127 follows a Keyboard's note an octave an octave; Cutoff 30
  takes 55 dB between the first and the eighth harmonic; Drive). Measured there and said in its text: with
  Reso 0 and Cutoff fully open the gain is already 9.6 dB down at 2.8 kHz, the ladder's own slow rolloff.
  Against the first version in its own build, seven settings: the same peaks and harmonics 1-8 within
  0.06 dB, except at full Cutoff, Reso and Drive, where it self-oscillates and the peak is 2.6 % apart.
- [Modules] zombieFredrik, Claude: **Byte, frame8's variant 18** (`modules/byte/`): bytebeat, from NM 3.03
  Dirty: a counter t that a Master input clocks (its pitch times 2^Rate) and sixteen one-line formulas of t
  with a constant A and a shift B, the low 8 bits out; a CV adds to A, a Reset starts t again. 294 words of
  code, its constants in X (the first had them as two-word instructions); the knobs reach the DSP as whole
  numbers, shifted down by their routines. Checked in G1-Emu: `modules/byte/check_byte.py` (every formula
  at two settings gives 200 values in a row of the formula worked out in Python; 256 levels; Rate, Master);
  against the first version in its own build, the same 32 cases: the same values in the same order.
- [Fix] zombieFredrik, Claude: **an unplugged master input reads E4, not the note** (329.6 Hz whatever the
  note, as Clavia's slave oscillators: measured with CSaw and Byte at C4 and C5). `g1rom.py`'s two comments
  and the TZFM's, CSaw's and Swarm's texts said "the note's own"; corrected. No code changes.
- [Modules] zombieFredrik, Claude: **CSaw and Swarm, frame8's variants 16 and 17** (`modules/csaw/`,
  `modules/swarm/`): two slave oscillators after Mutable Instruments' Braids (MIT), from NM 3.03 Dirty and
  written again in this repository's way (everything in X behind r3, one-word instructions). CSaw: a
  sawtooth held at a level for 3 to 63 samples after each wrap, then overdriven; Clean rounds its two steps
  with a polyBLEP, by its amount (156 words). Swarm: seven sawtooths spread by Detune, an overdrive, a
  highpass that follows the note; Clean sums them as squares and differentiates, which band-limits all
  seven wraps at once (186 words: the first had the seven saws written out twice, this walks them with
  r2). A frame's parameters are all 7 bits, so Clean is 0-127 in both (an amount in CSaw; in Swarm 0 or
  not). Subtypes 16 and 17: 5-15 are the aliases'. Checked in G1-Emu: `modules/csaw/check_csaw.py` (the
  pitch within 0.1 cent, the notch's 3 and 63 samples, its level through the overdrive, Level, and Clean
  taking what is not a harmonic from -20 to -32 dB two octaves up) and `modules/swarm/check_swarm.py`
  (the pitch, the outermost saws 13.8 % from the note at full Detune, HP, Drive, Level, Clean from -15 to
  -24 dB); against the first versions in their own build: CSaw at ten settings the same peaks and
  harmonics 1-10 within 0.03 dB; Swarm with Detune 0 the same peak and harmonics 1-8 within 0.03 dB, with
  Detune the same peak and the RMS within 0.3 % (the saws beat, so the spectrum of a half second differs).
  NME's layer must be written again for them (`tools/make_nme_data.py --layer ../Nomad2026/data`). Not on a
  real G1.
- [Docs] zombieFredrik, Claude: `EVALUATE.md` names the branch `packer-only` (the second packing alone on
  `main`) and where the NME branch is.
- [Tools] zombieFredrik, Claude: **the lab stack on `main` fa1d4a8, and the frames with the panel functions**
  (NOTES.md, "Frames and the panel functions in one build"; `EVALUATE.md`). `main` registers the types from a
  table now, as this stack did: ours is gone, the stack uses `register_routine`, which in a
  build with frames (only there) does not mark an internal type as registered; what else runs at boot (the
  libraries' upload) is `Build.boot`, called after it. Three faults of the frames next to the panel
  functions, found by `system/panel/check_panel.py` on the `all+panel` build and by reading `panel.s`: the
  moved type table was inside the variations' RAM (`$1E5000`; now `$1D1000`, ending where they start, and
  `system/panel/build.py` checks it); the panel read the OS's own type table, not the moved one
  (`relocate_code`, `TABLE_CODE_CONSTANTS`); the random read `curves.bin` past its 128 types for a variant
  (`panel.s`, `rand1`: a type of 128 or more is left alone, 8 bytes; `panel.m68k` reassembled, and the
  unchanged source gives main's bytes). `make_curves.py` keeps a frame's own type out, so `curves.bin` is
  the same from NME's data with or without the variants' layer. `check_panel.py`: one of its "as Clavia's"
  cases reads the display 450 ms after a press, while Clavia's own OS shows either of two states there by a
  few ms of boot time (0 voices at 6,000 ms of boot, 1 at 6,050); a bigger package boots a little later, so
  the case now also passes when Clavia's shows the same at 50, 100 or 200 ms more. New:
  `tests/check_panel_frames.py` (a variation with two variants in the patch, three randoms and back, the
  moved table untouched). On the 3.03b `all+panel` with everything of this stack is 8,906 bytes packed,
  past the update's 8,046: sector 6; the fourteen, the panel, frame8 and LPG are 7,843, and main's own
  `all+panel` 6,841 with this packing (7,981 with main's). Checked in G1-Emu: `system/panel/check_panel.py`
  (PANEL OK on `all+panel` with the frames in; before these changes its pitch recall and its randoms
  failed), `tests/check_panel_frames.py` (it fails on the stack as it was: no parameters seen for a variant, no random),
  and `tests/run_all.py` in a fresh three-folder setup on G1-Emu's `main` (5bc2afa) and NME's (7bfdc3f) with
  the variants' branch: ALL OK, 26 tests, the twelve aliases (the Micro's skipped; `check_frame8.py`'s live
  subtype left out there, and passed on a bench with `--custom-at`). A build without frames gives main's
  package byte for byte (the fourteen modules on the 3.03b, by hash). Not on a real G1.
- [Docs] zombieFredrik, Claude: **NOTES.md, "A type's seven routines, and r0"**: what each routine of a
  type's entry does (`+$00` a value's law on the 68k, `+$04` the write, `+$08`, `+$0C` the connections,
  `+$10`, `+$14`, `+$20` the display), and why a module must never use r0 (the kernel's two-step host write
  keeps its address there, unsaved). Asked for by Javier. And `EVALUATE.md`: what this lab branch holds, how
  to try it and what to decide.
- [Fix] zombieFredrik, Claude: **the folders' library is `lib/foldcore.asm`** (it was `lib/fold.asm`): the
  assembler keeps a source's words in `out/` by the file's name, and the Fold module's source is `fold.asm`
  too, so the two shared one file and whichever was built last sent the other back to the disassembler,
  which a clone without G1-Emu built (and the web builder) does not have. Found by building in a fresh
  clone next to G1-Emu's current `main`. Checked: the `all` build there, with no `dspdis`.
- [Tools] zombieFredrik, Claude: **the 68k assembler for anyone**: `tools/m68k-cross/Dockerfile` builds the
  image `tools/m68kasm.sh` runs (`docker build -t digitakt-cross tools/m68k-cross`: Debian's
  `binutils-m68k-linux-gnu`, amd64), for those without Digitakt-Mods' image; and `m68kasm.sh` no longer
  needs GNU's `realpath -m`, so it runs on macOS. Checked on an Apple silicon Mac (OrbStack): `unlz.s`,
  `noteout_poll.s` (TYPE=60) and `ctrlsend_poll.s` (TYPE=122) through the script give the committed
  `.m68k` files byte for byte (binutils 2.40; Homebrew's `m68k-elf-as` 2.47 gives them too).
- [Tools] zombieFredrik, Claude: **a second packing for the package** (`tools/lz.py`, `tools/unlz.s`, 74
  bytes): matches from anywhere in the package and of any length, with gamma codes, and the cheapest parse
  instead of a greedy one. The `all` build on the 3.03b: 10,311 bytes packed to 8,303; without the twelve
  aliases 7,697, which **fits a plain update again** (8,046), no sector 6. `unlz.m68k` is `unlz.s` through
  GNU as (`m68k-elf-as -mcpu=cpu32`; the same assembler gives the repository's other `.m68k` files byte
  for byte). Checked in G1-Emu: the package unpacks at boot and
  `tests/run_all.py` passes; with noise in the RAM before the boot too (a local bench option,
  `G1_RAMNOISE`), four seeds.
- [Fix] zombieFredrik, Claude: **a variant in a patch of several packets lost every module's parameters**: the
  frames' relink set `$00F1` in the OS's change mask (compile, cables), and a patch whose parameter dump came
  in an earlier packet than its custom values was compiled again without its parameters written again
  (Mux8-1 as a variant: Sel ignored, the 4Output at its initial level). Now `$03F1`, with the parameter
  bits. Found by `tests/check_aliases.py`, which passes with it.
- [Tools] zombieFredrik, Claude: **every module as a variant** (NOTES.md): `Build.alias` makes a module with a
  type of its own a frame's variant as well, sharing all of it (`modules/registry.json`, `aliases`: twelve
  modules, 1,095 bytes packed), and `tests/check_aliases.py` runs each one's own test with its patches
  rewritten to the frame. All twelve pass: control rate, LEDs, narrow parameters, a donor's routines, nine
  outputs, eleven inputs, twelve parameters. For the last a **second frame, `frame16`** (type 116, sixteen
  parameters): two frames in one build. Note Out and CtrlSend are not aliased (their 68k code asks for the
  type number). A demonstration: no module's number changes. With it: `patch_rom.new_build` (the frames
  and the aliases set up in one place), `tests/check_nme_data.py` knows frames (it built without them since
  the frames came, and found a variant under frame * 1000 + subtype; it passes), `check_frame8.py` takes 31
  as the subtype no build has (9 is the 8Counter's alias now), the frames' NME entries list twelve inputs
  and ten outputs (the most a variant has). `tests/run_all.py`: all pass (the Micro's skipped: no image).

- [Module] zombieFredrik, Claude: **LPG, a vactrol low pass gate, frame8's variant 4** (`modules/lpg/`): a lowpass
  and a VCA behind one vactrol (quick to open, slow to close, the tone gone before the loudness), a Ping input
  that strikes it, Decay, Level, VCA, Ring, Ping. NM 3.03 Dirty's LPG rewritten to this repository's
  conventions: 188 words, 29 X words, its three knob laws as 68k transforms. Checked in G1-Emu:
  `check_lpg.py` (Level, VCA 0, a ping from silence, Decay, the filter ringing with nothing at In, the Ping
  knob as its pitch), and against the original in NM 3.03 Dirty with the same patch and knobs: the steady
  levels within 1 %, the pings' tails within 5 %. The package: 24,114 bytes, 9,216 packed (sector 6). Not on a
  real G1.

- [Tools] zombieFredrik, Claude: **DSP libraries: code several modules share, once in each DSP** (NOTES.md,
  "Shared code: DSP libraries"). `g1rom.py`: `Build.library`, `library_upload` (the registration routine
  sends a library to every DSP's top of program memory, as the OS's uploader sends code), the allocator's
  two checks of a DSP's program words lowered by its size, `audio_type(..., library=)`; `dspasm.py`:
  `jsr name` is a call into a library, its address put in by the build. `lib/fold.asm` (`fold_core`, 30
  words). **Fold** is on it: 35 words where it was 61, the same sound. **StrikeFold**, frame8's variant 3
  (`modules/strikefold/`), is on it too: a wavefolder that is a VCA in the first 0.3 of its range, folds
  above and saturates past the last fold, with a Strike input that opens it for a moment and a Decay
  (Fredrik's idea, from the Make Noise DPO's Fold). Checked in G1-Emu: `check_strikefold.py` (the three
  zones, the strike, Decay, the library at `P:$FE2` on all four DSPs once and the call into it),
  `check_fold.py` as before, `check_frame8.py`, `check_tzfm.py`, `check_osc_string.py`,
  `check_flipflop.py`. The package is now 22,232 bytes, 8,511 packed: past the update's 8,108, so the build
  stores it in the flash's sector 6 and needs the update that erases it. Not on a real G1.

- [Docs] zombieFredrik, Claude: **the custom values are not among an editor's 13 requests** (NOTES.md, "More
  than 128 types"): the OS sends them for sub-command `$4F`, found when a patch built in NME with both
  variants came back from the synth as two empty frames. NME's branch asks for them; with that the same
  patch comes back as Fold and TZFM. Also noted there: frames are only built for audio-rate modules so far.

- [Tools] zombieFredrik, Claude: **a frame's variants reach NME as modules of their own**
  (`make_nme_data.py`, `entries`): each variant's entries get the index NME knows it by (frame * 1000 +
  subtype), `frame="..."` and `subtype="..."`, the frame's parameter count (its own first, then "unused
  n") and the custom parameter that holds the subtype; the frame says `role="frame"`, so NME does not
  offer it. NME's side is a branch of its own (Animatek-NME, "Escape frames: a frame's variants as
  modules of their own"). Checked: the layer files written into that NME tree, its tests pass with them;
  `g1patchtest` linked against it reads `frame8/both.pch` as two variants, sends it and it plays, and a
  variant added live by its index puts TZFM's code in the DSP (the NewModule packet carries the subtype
  among its custom values: no `$42` needed); `check_frame8.py` still passes with the older NME tree.

- [Tools] zombieFredrik, Claude: **room for 73 KB of modules: the flash's sector 6** (NOTES.md, "Room: the
  flash's sector 6"). The update utility takes a destination in RAM as well as in the flash, and the number
  of sectors it erases is one instruction in its RAM copy (`moveq #6,d3`): two bytes sent before the image
  make it 7. `g1update.py build` sends them for an image longer than an update erases by itself (`--rom
  rack|key`: `$10509A`, `$104EA4`) and takes images up to 458,720 bytes; `g1rom.py` stores a package too
  big for the 8,108 bytes in sector 6 (`SECTOR6`), the bootstrap staying where it was; `G1MODS_SECTOR6=1`
  to try it with any package. A build that fits the room is as before. Checked in G1-Emu with the boot
  ROM's own utility (a local update mode in `g1patchtest`: `G1_UPDATE_SYX`), on the rack's ROM and the
  keyboard's: Clavia's 3.03b installs; a second long image fails after 393,193 bytes as on the real G1;
  with the two bytes it completes, 7 sectors erased, the patch storage untouched; 3.03b goes back in
  after either; this repo's build with its package in sector 6 installs over a used sector 6, boots,
  says 3.09 and plays `frame8/both.pch` and `osc-string/string.pch`. Not on a real G1.

- [Tools] zombieFredrik, Claude: **escape frames: more modules than the 128 type numbers** (NOTES.md, "More
  than 128 types"). A frame is a type number a patch carries; an instance's custom value 0, its subtype,
  says which module it is, and inside the OS each variant is a type of its own (128 and up, which no patch
  carries), so an instance loads only its own variant's code. `g1rom.py`: `set_frames`, `escape_code`
  (the OS's five places: the section 91 handler, sub-command `$42`, the instance initialiser, the module
  and parameter dump writers), `Build._frames` (the type table moved to hold 256, its 183 references
  rewritten), `audio_type` for a frame and its variants; `patch_rom.py`: `frames` and `variants` in the
  registry, a variant's `"frame"` and `"sub"`, the frames' edits; `make_nme_data.py` leaves the variants
  out (NME gets the frame; the variants as modules of their own are NME's part, not done).
  **`frame8`, type 109**, eight parameters, a stub with two silent outputs; **Fold and TZFM are its
  variants 1 and 2** and give 119 and 116 back to the free types. A build without a frame is as before.
  Checked in G1-Emu: `modules/frame8/check_frame8.py` (both variants in one patch of two packets, each
  with its own peak; subtype 0 and an unknown one silent; the patch fetched back; the subtype sent live,
  which needs g1patchtest's `--custom-at`, not in G1-Emu yet; a bank store and load from the panel),
  `check_fold.py` and `check_tzfm.py` as variants, and all fourteen other modules' checks and
  `tests/check_insert.py` on the build with the table moved; `both.pch` plays the same on the 3.03b
  build. The package is 20,748 bytes, 7,990 packed: 118 bytes of the update's room are left. Not on a
  real G1; not on the Micro (`"micro": false`).

- [Modules] zombieFredrik, Claude: **TZFM, a through-zero FM oscillator, type 116** (`modules/tzfm/`): a sine
  that is a slave oscillator (Master, with Pitch and Fine as a ratio to it), linear FM through zero with
  Index and a CV for it, and Feedback. The first module with a **master input**: `connection_routine` and
  `audio_type` take `masters=`, the inputs connected with the OS's `$124228` ($124248 in the 3.03b, the
  same code) as the OscSlv's are, so the word reads the master's increment, or the note's with nothing
  plugged in. Not looked up in the Micro's OS: `"micro": false`. Its **knob laws are 68k transforms**
  (Pitch: 2^((v - 64) / 12) as 8.16 by a 12-entry table and a shift; Fine: 2^((v - 64) / 1200) / 2 by a
  quadratic), so the DSP only multiplies: 64 words, where the first version in its own build had 101. With
  it the package is 19,944 bytes, 7,504 packed: it fits an OS update, with 604 bytes left. Checked in
  G1-Emu: `modules/tzfm/check_tzfm.py` (the master's note within 0.1 cent, an octave up and down and a
  fifth, Fine +-26 cents within 0.03, a sine 63 dB clean, Feedback's second harmonic, FM spreading the
  spectrum, an oscillator's level), on the factory OS; it plays the same on the 3.03b build (-54.1 dBFS,
  262 Hz with `tzfm.pch`); against the first version in its own build: the same peaks, the spectrum
  within 0.01 dB at five settings and Feedback alone within 0.001 dB. The other checks run again: Fold,
  Osc String, `tests/check_insert.py` pass. Not on a real G1.

- [Modules] zombieFredrik, Claude: **Fold, a wavefolder, type 119** (`modules/fold/`): Serge-style, In and a CV
  for the fold, Fold, Symm, CV amt and Out; the input driven up to 16 times, folded back into -1..1, the
  tips rounded, a DC blocker after it. The second audio-rate module, and the first from outside: written
  first for another G1 build (its own assembler, a scratch area in Y, two-word instructions) and written
  again here in G1-Mods' way, its data in X and one-word instructions: 61 words where the first had 99.
  With it the package is 18,596 bytes, 6,964 packed (it was 17,530 and 6,589): it still fits an OS
  update. Checked in G1-Emu: `modules/fold/check_fold.py` (the sine through at Fold 0, the folds'
  crossings and harmonics, Out as a fraction, Symm's second harmonic, no DC), on the factory OS; it plays
  the same on the 3.03b build (-43.4 dBFS, 832 Hz with `fold.pch`); against the first version in its own
  build, five settings: the same peaks and harmonics 1-7 within 0.01 dB. `tests/check_insert.py` passes;
  `tests/check_nme_data.py` not run (it needs NME 0.25's layer files, not at hand). Not on a real G1.

- [Web] Claude: **the panel functions in the web builder** (Javier). Step 3 of the builder is a
  tick of their own (on by default, off on the Micro) with the keys' table, in English and
  Spanish; the page builds with `+panel` as `tools/patch_rom.py` does, and the panel alone also
  builds. `make_bundle.py` packs `system/panel/` (build.py, panel.m68k). Checked: `builder.build`
  gives byte for byte the command line's OS for all+panel, all and panel on the 3.03b updater; the
  page in headless Chromium with Pyodide builds the three (g1mods-all-panel-os.bin, 7.8 of 7.9
  KB); `tests/run_all.py` ALL OK.
- [Docs] Claude: **README**: a real G1 boots and plays the builds since the first one (the "did
  not boot" of 2026-10-26 was out of date); a "Panel functions" section with the keys, and "Known
  issues" with **two Note Outs in one patch hang a real G1** (issue #9, opened today). Note Out's
  page says it too (module.json notes, English and Spanish).

## 2026-12-04

- [Notes] Claude: **a patch that hangs the real G1 in slot C** (NOTES.md): Javier's "Midi Seq",
  two Note Outs and two Randoms. G1-Emu (the `all` build) does not hang with it in slot A
  (g1patchtest) nor in slot C through NME (uploaded, fetched back twice). Next step on the
  hardware written down: the patch without the Note Outs.
- [Notes] Claude: **tried on the real G1** (Javier): the patch without the Note Outs loads into
  slot C, and with one Note Out back too: the hang comes from two Note Outs in one patch.

## 2026-11-21

- [Notes] Claude: **the knob events** (NOTES.md, "The knobs and the master volume, as events"):
  the dispatcher's `jsr` at `$100EF4` hands every knob to `$102CC0`; the master volume (index
  `$12`) sets the volume whatever is held, and the other knobs are dropped while Shift is held.
  Read in G1-Emu's disassembler, for Javier's idea of Shift + Master through the variations.

- [System] Claude: **the randoms go from 1 to 999** (Javier: as the NM's presets, and short to
  note down). Shift + Assign jumps to the timer's count modulo 999, plus 1; Assign + Up goes from
  999 to 1. 8 bytes more: 7,981 of 8,054. Checked: `check_panel.py` (the jump shows a number of
  1-999; PANEL OK), `tests/run_all.py` ALL OK.

- [System] Claude: **the randoms start again at 0 on another patch** (Javier). When a step finds
  the slot's base gone (another patch loaded since), Assign + Up goes to Random 1 and Assign +
  Down to Random 0, the new patch itself, instead of going on from the old number; Shift + Assign
  keeps its jump. A patch with the very same modules as the last one counts as the same patch
  (the check is by structure). 24 bytes more: the package packs to 7,973 of 8,054. Checked:
  `check_panel.py` (at random 3, a module added, then Up shows Random 1 and Down Random 0; PANEL
  OK), `tests/run_all.py` ALL OK.

- [System] Claude: **the randoms as a row of presets, no undo** (Javier's idea). Random N is the
  slot's base (the patch as it was before random 1, kept in the block the undo used) mutated with
  seed N: Assign + Up goes to N + 1, Assign + Down to N - 1, Random 0 is the base, and Shift +
  Assign jumps to the timer's count. A step recalls the base first, so the same number of the
  same patch is always the same random; the timer no longer goes into the generator. Each slot
  keeps its own N; a base of another patch is taken again. 7944 bytes packed of 8054. Checked:
  `check_panel.py` (variation A stored at 1, at 2 then down, at 1 then 0 then up: the same values
  byte for byte; at 2 then down twice: the patch's; random 3 moves the pitch; Shift + Assign shows
  a number once Shift is let go), `tests/run_all.py`.

- [System] Claude: **the random says so, and differs every time** (Javier: one presses and does
  not know whether it happened). The display shows "Random 12", how many randoms so far; with
  Shift + Assign once Shift is let go (the OS's voices line is up while it is held: the panel lets
  the OS take the release, then writes over it). The 68331's free-running timer (TCNT, `$FFF90A`)
  is stirred into the generator at each random, so a press a moment earlier or later, or after
  another power-on, gives another one; no seed to set (a random worth keeping goes into a
  variation). 7929 bytes packed of 8054. Checked: `check_panel.py` ("Random 1" after Assign + Up,
  and after Shift + Assign once Shift is let go), `tests/run_all.py` ALL OK.

- [System] Claude: **panel functions on Assign, and a bolder random** (Javier, after trying them
  on his real G1). Assign + Left/Right then A-D stores or recalls a variation, Assign + Down is the
  undo, Shift + Assign (or Assign + Up) the random; Shift + the navigator is the OS's again. The
  random moves one parameter in two by up to 60 % of its range (was one in five by 40 %, NME's
  default). With Shift held the display keeps the OS's voices line, so Shift + Assign shows no
  "Random". 7795 bytes packed of 8054. Checked: `check_panel.py` with the new gestures (Shift +
  B, Up and Left as in Clavia's), `tests/run_all.py` ALL OK.

- [Docs] Claude: ROADMAP, panel functions phase 4: in G1-Emu the variations and undos now survive
  closing the project (the plugin keeps them in its state, G1-Emu ebc2d40). Checked by Javier in
  Bitwig: stored, project closed and reopened, recalled.

## 2026-11-20

- [System] Claude: **panel functions, phase 3: random and undo.** On the patch screen Shift + Up
  stores the active slot as its undo and mutates it as NME's Patch Mutator does by default (one
  parameter in five, by up to 40 % of its range, in its curve's shape); Shift + Down brings the
  undo back. Which parameters move and how is `system/panel/curves.bin`, made by `make_curves.py`
  from NME's `modules.xml` with the Mutator's rules (getMutationCurve), the mixers, In/Out, Morph
  and our MIDI modules out, and in our other modules their switches and pattern set-up. The curves
  are worked out in Q15 on the 68k (a^2.5 by a square root, the centred cube, their inverses by
  halving). To keep `all+panel` within an update: `tools/lz.py` takes the cheapest parse (some 3 %
  smaller, same unpacker) and the types are registered from a table (`g1rom.register_routine`,
  772 bytes less); packed 7,766 of 8,054. NOTES.md, "Room in the update". Checked in G1-Emu on
  the 3.03b (`check_panel.py`): six randoms move OscA from 262 Hz to 270 Hz and the undo brings
  262 Hz back; on a big patch some 25 changes, all in range, each undone and told to NME; the whole
  battery passes. Not on a real G1.

- [System] Claude: **panel functions, phase 2: four variations a slot.** On the patch screen, Shift +
  Left then A-D stores the active slot's parameter values and morph values; Shift + Right then A-D
  recalls them, through the OS's own routines (value into the record, marked for the editor, and to
  the DSP), only what differs. A variation keeps the patch's shape and a recall of another patch's
  is refused. In RAM the OS never touches (`$1D4000`), lost at power-off. 882 bytes of 68k; with
  every module still fits an update. Checked in G1-Emu on the 3.03b (`system/panel/check_panel.py`):
  OscA edited from 262 Hz to 9966 Hz and recalled back to 262 Hz; morph group 1 to 10 and back to 0,
  NME told of both; an empty variation and one stored before a module was added are refused; the
  whole battery passes. Not on a real G1.

- [System] Claude: **panel functions, phase 1**: on the patch screen, Shift + a navigator key is
  ours (`system/panel/`, 146 bytes of 68k on the button handler's call; `tools/patch_rom.py
  all+panel` or `panel`, not on the Micro yet). For now it only writes what it will do (Random,
  Store var, Undo, Recall var) on the display's second line. Where the OS takes the buttons, the
  mode and the Play screen are in NOTES.md. Checked in G1-Emu on the 3.03b
  (`system/panel/check_panel.py`, now in `tests/run_all.py`): the four texts; without Shift, in
  Edit (Shift + Right steps the module) and Shift + a slot the display is as Clavia's OS's; the
  whole battery passes. Not on a real G1.

- [Docs] Claude: **plan for panel functions in the OS** (Javier's idea): on the patch screen, Shift +
  Up a random (a mutation by NME's Mutator rules, without Mixer, In/Out and Morph), Shift + Down its
  undo, Shift + Left/Right then A-D store and recall four variations of the slot's values. In
  `ROADMAP.md` with its four phases. Nothing built yet.

## 2026-11-14

- [Tools] Claude: **every parameter of our modules can be edited from a G1's own panel** (#6,
  Nocticore: 8Steps showed only Step 1 and Reverse, TuringMachine only Prob). A type's `+$2C` is the
  list of its parameters in the order the panel's Edit mode walks them, one byte each (OscA `00..09`,
  Mixer (3) `00 01 02`); ours took the donor's, the ClkDiv's default `00 0A`: parameters 0 and 10.
  `Build.add_type` now gives every type with its own count the list 0, 1, 2... Checked: in G1-Emu on
  the 3.03b, Edit and Right through an 8Steps walk all twelve (Step 1-8, Steps, Start, Reverse, Level)
  and wrap; after boot every one of the 14 types has its own full list; the whole battery passes.
  Not yet on the real G1 (the image needs installing again: `Roms/os-303b-all.bin`).

- [Tools] Claude: **the modules build on Clavia's 3.03b update, the OS a real G1 runs** (Javier: his G1
  with modules started with "Empty patch" whatever Shift+Store kept). Every rack build was on the ROM's
  factory OS, which never reads the stored synth settings back at power-on. `patch_rom.py all
  <3.03b updater or image> out.bin` now builds into the 3.03b (`G1MODS_TARGET=rack303b`): it is the
  factory OS moved `$20` up, code and RAM, so every known address moves `$20` and the assembled
  routines are relocated (NOTES.md, "The 3.03b update as the base"). Checked in G1-Emu: 14 types, it
  fits an update (6,454 bytes packed), 12 module checks pass as on the factory base and Note Out's
  MIDI is right; Ctrl Send and FlipFlop fail on the test LFO's starting phase only. Javier, in G1-Emu
  with this build as `os =`: Shift+Store, closed and opened again, the preset comes back; and **on Javier's real G1**: installed with
  NME's Update Synth OS, the modules play and Shift+Store keeps the preset across a power cycle.
- [Web] Claude: **the web builder asks for Clavia's 3.03b updater** (the `.exe`, its zip or the image)
  and gives the OS update built on it; the 3.03 ROM still works, with a note that its OS starts with
  "Empty patch" (no ROM is offered for a 3.03b build). English and Spanish texts, README. Checked:
  `web/builder.py` with the `.exe`, the zip and the image gives the same OS, byte for byte the one
  installed on Javier's G1; the ROM still builds; `node --check` on app.js; the whole battery passes
  on the default base (rack and Micro). Not driven in a browser here.

## 2026-11-06

- [Roadmap] Claude: **Euclid, a Euclidean rhythm module**, written down as an idea in ROADMAP.md at
  Javier's request (Clk/Rst in, Steps, Hits and Rotate, the pattern worked out on the 68k into a
  mask). Nothing built yet.

## 2026-11-01

- [Module] Claude: **the Scope is out of the repo and in quarantine** (Javier's call: it works
  only halfway and there are better things to do). It never shipped, so nobody's patches depend
  on it. The module is whole in `/mnt/SPEED/ARCHIVE/g1-mods-scope-cuarentena/`, with a LEEME.md
  saying what worked, the fault still open (**a Scope in the patch stops sequencers advancing**)
  and what was already ruled out. Type 93 stays out of `free` in `registry.json` so it cannot
  land on another module. NME's side was reverted and its layer regenerated; both batteries pass.
- [Note] Claude: **what is worth keeping from it** stays in NOTES.md, because it holds for any
  module: how to send a message of our own to the editor on the PC port (`$3C`), that **r5 is
  not scratch between modules** (r2 is) and that **a lua's offset is signed and 5 bits**, so a
  module with more than 15 X words has to move r3 on in several.

## 2026-10-31

- [Module] Claude: **Scope** (type 93, from the free list; issue #1): an oscilloscope. In is sent to the editor as its value, which NME draws as a trace of the last two seconds over a zero line, and Thru passes In unchanged. The value goes out through the OS's meters, measured first in G1-Emu: 14 bits, exact (a fixed 5000 came back as 5000), about 30 values a second, one entry a message. Enough for LFOs and CV, not audio. Clamped to 0..16383 (a +64 signal shows at the top, not wrapped). `check_scope.py`: a square LFO from 0 to +64 units gives exactly 8192 and 16383 on the meter, about 28 messages a second, and Thru is not silent. The whole battery (`tests/run_all.py`) passes. Not tried on a real G1. Panel picture still to do (`images/panel.png`).
- [NME] Claude (uncommitted in the NME repo): **a `scope` light** in NME's theme: the trace of the module's 14-bit meter over the last two seconds, zero line and frame, drawn at each paint (`PatchCanvasPainting.cpp`, `PatchCanvasComponent.h`); a scope takes two meter slots (`LightMeterLayout.cpp`). The layer is regenerated (`mods-modules.xml`, `mods-theme.xml`), NME's unit tests pass and the app builds. Not clicked with a synth: the picture is to see in NME.

- [Module] Claude: **Scope's declared height was wrong** (6 rows for a 60 px panel): the rule across every module is panel px / 15, so it is 4. With 6 the editor reserved two rows too many under it.
- [NME] Claude (uncommitted): **one trace per Scope**, keyed by section and container index and not by the light's component-id alone, which every Scope shares: two Scopes in a patch drew into the same trace.
- [Note] Claude: **"Patch corrupt" with a Scope in the patch is the synth not having the type**. Seen on 2026-10-31: NME offers the mods modules to any OS that says 3.09, so a Scope can be put in a patch that a G1-Mods OS built before the Scope cannot take, and the upload comes back corrupt. The editor also drew a ramp in the trace, which was the meter slots of the module after it (a sequencer's step), not a signal. Rebuilding the ROM (`./run-g1emu.sh`, which does it) and restarting the emulator fixed both: checked end to end with an LFO into In, the meter streaming (8362, then 0) and the trace drawn. A running emulator keeps the OS it booted, so the file being rebuilt is not enough.
- [Module] Claude: **the Scope's trace was not the signal** (Javier saw a sawtooth where a sine was patched). The module's value is read by the OS through the DSP's host port while the DSP runs, and **that read comes back 0 when the two collide** - a few times a second while the editor is talking to the synth, and in bursts while a patch is being edited. Drawn as a point, each one was a line down to the floor, which is what made the sawtooth. The DSP now holds its value to **1..16383 and never sends 0**, so 0 means "no reading" and the editor drops that frame. Measured first: the emulator's meter stream is a clean sine (12501, 8186, 3876, 922, 22, ...), so the module's arithmetic was never at fault. `check_scope.py` has a case for it (0 is never sent) and the whole battery passes. Seen right in NME afterwards: a 0.57 Hz sine, one cycle across the two seconds, on the zero line.
- [NME] Claude (uncommitted): **the trace is sampled where the frames arrive** (`setLightMeterData`), not while painting. Painting is coalesced by the toolkit, so it saw only some of the frames and the gaps came out as straight runs across the trace. Frames that read 0 are dropped (above). A canvas only walks its modules for this when it holds a Scope, worked out with the slot table.
- [Module] Claude: **the Scope draws a real waveform now** (issue #1, Javier: a 24.5 Hz LFO was unreadable). The meter channel carries one value some 30 times a second, so anything above a slow LFO was aliased beyond saving: no change in the editor could recover it. The module now **fills a buffer at control rate (24 kHz) and the OS sends the whole sweep**, the second way the issue set out, taken because the first fell short. Following VCV's Fundamental Scope: the buffer is filled by the module and only drawn by the editor, and a **trigger** (a rising edge of In through zero, or a quarter second without one) starts each sweep so a repeating wave stands still. **Time** (a new parameter) sets the width, 21 ms to 2.7 s. 32 points a sweep: a module may have 45 X words (13 and the buffer) and 53 is refused, and the patch's modules share that budget. Checked in G1-Emu (`check_scope.py`: the sweeps arrive, 32 points, and 52 of 52 are identical with the trigger) and seen in NME: a 12.2 Hz sine, three and a half cycles, which the old path could not draw at all. Not on the Micro (its main loop lacks the hook, as Note Out and CCOut). Not tried on a real G1.
- [OS] Claude: **a message of our own to the editor** (`$3C` on the PC port), found by reading the OS's meter sender: wait for `$1177A2`, fill `$160CCA`, its length in `$162CCA`, and `$109EFE` sends it with the envelope and checksum. Up to 250 bytes a message. NOTES.md has it.
- [Fix] Claude: **the main loop has very little to spare.** A first poll that looked at 16 module pointers a turn and read a whole buffer at once left the **FlipFlop firing between clock edges in its own test, with no Scope in the patch**: Note Out and CCOut poll there already and the OS does things on time in it. The poll now looks at 2 pointers a turn and reads 4 points, sending once it has the sweep. Worth remembering before anything else is hung on that call.
- [NME] Claude (uncommitted): the `$3C` message decoded (`NmMessages`), carried to the canvas (`ConnectionManager`, `MainComponent`) and drawn as the sweep it is; the old trace, which sampled the meter, is gone. `check_step_seq_5.py` also reads a meter message only when the whole of it is there, now that the log holds ours too.
- [Module] Claude: **the Scope's points are a band now, not a sample** (Javier: a 5.8 Hz sine came out as spikes, noise as a wobbly wave, a clock's pulses not at all). Each point carries the lowest and the highest the signal reached while it lasted, as VCV's Fundamental Scope does, packed 7 bits each in one X word; the editor fills between them. A clock's gates are drawn now. 16 points a sweep.
- [Fix] Claude: **the Scope was stopping other modules** (sequencers stood still, and four module tests failed with no Scope in their patch). Not its size: **it used r5**, and r5 carries across modules. r2 is the scratch one (NOTES.md); with r2 the whole battery passes.
- [Fix] Claude: **a lua's offset is signed and 5 bits here**, so `lua (r3+$1f),r3` stepped r3 *backwards* instead of 31 forward. A module with more than 15 X words has to move r3 on in several lua, which is what the Scope does now. Worth knowing for any module with a buffer.
## 2026-10-30

- [Docs] Claude: **panel pictures for CCOut and 8Steps**, taken by Javier in NME (CCOut had Note Out's as a placeholder; 8Steps' was the five-step panel). Note Out's still shows the panel without Mute.
- [Module] Claude: **Note Out gets Mute** (a button between Vel and Thru, Javier's idea to mute a track simply): the gate counts as low while it is on (`and` with a mask word in the DSP), so a note held is turned off on its falling edge and no more go out; Gate thru is left as it comes. A third parameter: **patches saved with the earlier Note Out (two parameters) need to be made again**, as a stored patch is read with the module's parameter count. Tested in G1-Emu (on from the start: nothing out; on at 2 s: the note turned off, then silence). `check_mark.py` also skips a reply cut one byte earlier.
- [Module] Claude: **CCOut's panel, aligned** (Javier's third pass): his layout with the four knobs on one row, their number boxes on another and the titles centred over them, evenly spaced (43 px apart); In, Thru and Send on the right edge's grid.
- [Module] Claude: **CCOut's panel, tighter** (Javier's second design from the web designer): 60 px, four rows; titles over the knobs, number boxes under, In on the left, Thru and Send on the right.
- [Module] Claude: **CCOut's panel is Javier's own design**, made in the web designer and sent as its XML: Ctrl, Value, Level %, Chan in an aligned row of knobs and number boxes (90 px, six rows), In and Thru on the left and right, Send under Thru. Layer regenerated (`check_nme_data.py` OK).
- [Module] Claude: **CCOut gets a Level control** (0-100 %, as 8Steps'): the CC that goes out is that share of the value (`mpyr` in the DSP, rounded, so 100 % is exactly the value). Javier's use: the Value knob alone sends the CC when turned, with nothing in In, so a knob assigned to one of the synth's panel knobs makes it a CC controller; that already worked (`live: Value to 100` in the test) and the docs now say it. Panel: a second row (75 px) with Level under Value. Checked in G1-Emu (`check_ctrl_send.py`, a new Level 50 % case: Value 100 goes out as 50) and the other cases. Not tried with a real panel knob assigned.
- [Web] Claude: the panel designer is marked **beta** in the sidebar and on its own page.
- [Module] Claude: **8Steps: Start is now the first step of the loop** (Javier: it only counted after a reset). The loop runs from Start to Steps: with Start 2 and 8 Steps it plays 2 to 8 and starts over at 2; in reverse, Start goes to the last step. A Start past the last step counts as the last, and a step outside the loop (Start or Steps turned while playing) is brought in at the next clock. A reset still goes to Start. Checked in G1-Emu (`check_step_seq_5.py`): Start 3 plays only 3 and 4 with no reset, Start 2 backwards plays 4, 3, 2; the earlier cases and the CtrlSeq sync still hold.
- [Web] Claude: **panel designer, phase 1** (`web/designer.html`, in the sidebar as *Panel designer*): drag a module's knobs, buttons, connectors, labels, displays and LED rows on a 255 px panel, edit their position, size, text and ids, add from a palette, start from any of our 14 modules, and take the theme XML out (copy or download). `make_bundle.py` writes `web/designer-templates.json` (ignored, made on deploy). Checked in headless Chromium: loads a template, adds every palette element, and all 14 templates come back out identical (compared as XML). Drag and the property fields not tried with a mouse.
- [Module] Claude: **8Steps gets Rnd and Clr and a Level control** (Javier). Rnd and Clr sit where NoteSeqA's do (top row, x 78 and 100) and work in NME's editor, which writes the eight knobs (random, or back to their default): NME's rule for what a sequencer's steps are now also takes parameters named `step N` (`PatchCanvasMouse.cpp`, uncommitted in the NME repo). Level, 0-100 %, scales Out (a fraction in an X word, the DSP multiplies; 16 data words now). Panel: Steps, Start, Fwd/Rev (smaller) and Level move left, and Out sits under step 8's knob. Checked in G1-Emu (`check_step_seq_5.py`, a new Level 50 % case); Rnd/Clr only by reading NME's code, not clicked.
- [Module] Claude: 8Steps and CCOut panels adjusted again after Javier saw them in NME: 8Steps is two rows (Clk with the knobs, Rst with Steps, Start, Fwd/Rev and Out), 90 px; CCOut's controls moved up from the base. XML only; the layout is Javier's to judge in NME.
- [Module] Claude: **renamed and redrawn** (Javier, after seeing them in NME: cramped, the title over the labels). The Address Sequencer is now **8Steps** and CtrlSend is **CCOut** (the type and the folders stay); both panels are bigger (8Steps 120 px tall, CCOut 45) with the title clear of the controls, and Start, Value and Reverse have a default of 0 (Start came up at 5). Checked: the XML only; seen in NME after a rebuild is Javier's.
- [Module] Claude: **CtrlSend** (type 122, from the free list), after the G2's CtrlSend: a control change out of the G1's MIDI OUT. In (control, added to the Value knob, kept to 0-127) and Send (a rising edge sends again), Ctrl, Value, Chan, and In thru. It sends when the value changes; a CC waits for the next turn when the MIDI OUT's queue is more than half full. The DSP only packs the value and Send's edge count; the 68k (`ctrlsend_poll.s`, the copy of Note Out's mechanism) reads it in the OS main loop. **`Build.chain_call`** now lets several modules share the main loop's first call (Note Out moved to it). Checked in G1-Emu (`check_ctrl_send.py`): the LFO's ramp one CC a step, Chan and Ctrl, the knob live, Send, nothing without it, and with a Note Out in the same patch both send. 16,998 bytes of modules, 6,307 packed: it still fits an OS update. Not tried on a real G1; panel image is Note Out's placeholder; NME's layer regenerated in the NME repo, uncommitted.

## 2026-10-29

- [Module] Claude: **the 5-Step Seq is now the Address Sequencer** (AddrSeq, after Bogaudio's ADDR-SEQ), still type 123: eight bipolar knobs, **Steps** (length 1-8), **Start** (the step a reset goes to) and **Reverse**, with eight step LEDs. It starts armed, so the first clock plays Start; a reset arms it and the next clock goes to Start. A patch saved with the 5-Step Seq keeps its five knobs and takes the defaults for the new three (8 steps, Start 1, forwards). Checked in G1-Emu (`check_step_seq_5.py`): order, LEDs, in step with a CtrlSeq, live knob, eight steps, reverse and Start. The folder keeps the name `step-seq-5`; the panel image is the old one.
- [Docs] Claude: ROADMAP gets the next module, **CtrlSend** (a CC out of the MIDI OUT, after Note Out), with what to settle first (two modules cannot both redirect the main loop's first call). Not started. Local change, not committed.
- [Web/Docs] Claude: **the Micro Modular is no longer offered** (Javier: nobody knows what a real Micro does with an OS update, so nothing public for it). The web builder refuses a Micro OS with a message (`MICRO_ENABLED = false` in `web/app.js`; its lead and drop text are gone from the page), README and both INSTALL guides say it is not supported, the ROADMAP says why. The tools, `tests/check_micro.py`, NOTES.md and G1-Emu's Micro model stay. Checked: JSON valid; page not opened.
- [Docs] Claude: the install guides (English and Spanish) and the web builder's Micro text now give the second way into G1-Emu's Micro: *Update mode (test)* (`Ud`) with NME's *Update Synth OS*, a patch button at `St`, `rd` at the end; said to be a stand-in, with Clavia's own updater sending the same stream. Checked: JSON valid, the Spanish key matches `app.js`; the page not opened.
- [Docs] Claude: NOTES.md records the capture of Clavia's Micro updater against G1-Emu's Micro update-mode stand-in: same stream as the rack's, identical to `g1update.py build` but for the last block's padding. Checked: compared 3,164 messages.
- Claude: **`run-nme.sh` is gone.** It started a special NME built from the `mods-layer` branch (a binary kept outside the
  repo), which is not needed since the layer is in NME's `main` (0.25): any NME from `main` offers the modules to a synth that
  says 3.09, and a stale copy of that binary was what made a modified Micro look unrecognised. The README says to use NME
  0.25 or later. `run-g1emu.sh` stays (it builds the ROM and starts G1-Emu with it and a flash of its own).
- Claude: **the web builder builds for the Micro Modular too.** In step 1 the file can be the rack's ROM or what a Micro has in
  its place: Clavia's Micro updater (`.exe`, or the zip that holds it, or the extracted image). `patch_rom.identify()` says which
  it is (or what is wrong with it) and `patch()` takes it from there; `g1rom.set_target()` replaces reading the target once at
  import, so the page builds for either one after the other; `g1update.extract_updater()` reads the OS out of the updater (the
  same as G1-Emu's `extract-os.py`). On the page a Micro greys out Note Out (not on the Micro), builds twelve modules, shows
  room against the Micro's 38 KB, hides the ROM box (a Micro has none) and gives one file, `g1mods-micro-all-os.bin`, marked
  experimental and not to be installed on a real Micro. The command line takes the same files without `--micro`. Checked in
  headless Chromium: a junk file is refused with a reason; the Micro updater is accepted; the page's OS update equals the
  command line's byte for byte; then the rack ROM in the same page gives `os-all.bin` and `rom-all.bin` byte for byte.
- Claude: **the modules go into the Micro Modular's OS** (experimental; in G1-Emu's Micro model only). Javier had said a modified
  Micro could not be done for lack of its ROM; but the Micro runs the same code base as the rack, relocated, and what the
  patcher takes is the OS, not the ROM. `tools/patch_rom.py --micro all <Micro 3.03b image> out.bin` builds twelve of the
  thirteen modules into the Micro's update image (Note Out is out: its two hooks are in code that differs). How: the two OSes
  lined up on 136,810 shared 24-byte runs, every OS address the patcher names translated (`MICRO_ADDR` in `g1rom.py`, 20
  addresses, each checked by its first bytes; `tools/micro_check.py` redoes it on your images), the Micro's type table
  found at `$17C09C` (31 of 31 uses of the rack's `$1C3B00` agree), the package after its smaller OS (39 KB of room against the
  rack's 8). `m68k()` translates the `jsr` and `move.l #` operands and stops on an address it does not know. Checked with the new
  `tests/check_micro.py` in G1-Emu's Micro model: it builds (393,184 bytes), says 3.09, the twelve types are registered and nothing
  else in the table changed, and every example patch is taken and plays (FlipFlop's LED moves, so its code runs). The rack
  build is byte for byte what it was, and `check_insert.py` passes. **Not tried on a real Micro**, which nobody here has: treat it as
  emulator-only. Notes in `NOTES.md` ("The Micro Modular"), roadmap and install guides updated.
- Claude: **it says that the Micro Modular is not supported.** G1-Mods builds on the rack's 3.03 ROM, and a Micro runs its own
  OS (another binary, one DSP, no ROM image to rebuild: its OS comes out of Clavia's updater), so a modified ROM
  loaded for G1-Emu's Micro model changes nothing: the Micro's own OS runs. Found by Javier trying it. Said in
  `ROADMAP.md` (what it would take: a patcher for the Micro's OS image, not started), both install guides and the
  builder's step 1 (English and Spanish). Checked: the page loads and the text shows in both languages.
- Claude: **the web is in Spanish too, with a language selector** left of the sun/moon button. It follows the browser's
  language the first time and remembers the choice; changing it redraws the page in place (the ROM, the ticked
  modules and the builder's state stay). How it is built: the HTML and the code stay English and are the source;
  `web/lang-es.json` maps each English text to its Spanish, and `web/lang.js` applies it to what is on the page and,
  with an observer, to whatever the code adds later; texts with numbers go through `tx("... %0 ...", n)`. The six
  guides are in `docs/es/` (bundled as `guides_es`) and every module has a `module.es.json` with its summary, about,
  usage, notes and patch notes in Spanish (`es` in the bundle; a module without one shows its English). Also found
  while doing it: the overview's warning had been replaced by the builder's one, restored. Checked in headless
  Chromium with the real rack ROM: the whole builder runs in Spanish (ROM accepted, 5.6 of 7.9 KB, build, downloads),
  switching to English and back keeps the ticks and the status lines, no Spanish text is left in English mode, and
  all 15 pages render; the mobile top bar fits the selector.
- Claude: **the guides say the way back can go through NME too.** Besides Clavia's own 3.03b updater, NME's *Device >
  Update Synth OS* installs Clavia's original OS image (a `.bin`; NME does not read the updater's `.exe`) the way
  it installs ours. `docs/INSTALL.md` (what you need) and `docs/RECOVERY.md` (step 3) say so, and where to get the
  image before flashing anything: the `os` folder of G1-Emu after Clavia's update, or `tools/g1update.py unpack`
  of a recorded `.syx`. It is Clavia's, so never shared. Checked: NME's file chooser takes `*.bin` only.
- Claude: **the changelog page is gone from the site.** It rendered this file into a long page that only the people
  working on the project read, and its link sat in About. The page, its route, its link and its copy in the bundle
  are removed (the bundle goes from 313 to 261 KB); `CHANGELOG.md` stays in the repository, where GitHub shows
  it. An old `#/changelog` address opens the overview. Checked: About, Contribute and the old address load and the
  builder is ready.
- Claude: **the guides and the page say the minimum is Animatek NME 0.25.** The first version with the G1-Mods layer
  (it is in NME's `main` since 2026-10-29; `Update Synth OS` is older, the modules it offers are not). Said in
  `docs/INSTALL.md` (what you need), `docs/NME-G1EMU.md`, `docs/MODULAR.md`, `CONTRIBUTING.md`, the README, the
  overview's "How it works" and the builder's step 4. NME's version number is still 0.24.0 until 0.25 is released.
- Claude: **the builder is locked until the risk is accepted.** The "I have read it" box moves from step 3 up to the
  warning at the top of the page, and steps 1 to 4 (the ROM, the modules, the build, the downloads) are dimmed and
  inert (no click, no keyboard, no file drop) until it is ticked; unticking locks them again. Its text also no
  longer says "tested only in the emulator", which contradicted the warning above it (13 modules have played on a
  real G1). Checked with the real ROM in headless Chromium: locked at load (steps inert, "Build" disabled), unlocked
  on ticking, then the ROM is accepted, the meter reads 5.6 of 7.9 KB and a build gives the OS update.
- Claude: **the builder's room meter.** It looked broken twice over. (1) Before a ROM is given the bar stayed empty
  with only "13 of 13 modules ticked"; it is now hidden and the line says what it waits for (the ROM, or the
  builder loading). (2) With a ROM it compared the modules' size *before* packing (14.6 KB) with the room for the
  *packed* package (7.9 KB), so a build that fits showed a full bar and "14.6 KB of the 7.9 KB"; `web/builder.py`
  now reads the packed size when the log gives one, so all 13 modules read **5.6 KB of the 7.9 KB**. Checked with
  the real rack ROM in headless Chromium: the ROM is accepted, the meter is at 71%, and a full build gives both the
  OS update and the ROM download.
- Claude: **the builder's module cards are minimal.** Each one in step 2 had the type, kind, author, version and the
  whole summary, a screenful of text to pick from. It is now the tick, the name, the author and a "Page →" link to the
  module's own page, where the rest is; the "G1-Emu only" warning stays on the card because it changes what the build
  gives. The grid is narrower (230 px cards) so more fit a row. Checked: headless Chromium, 13 cards in rows of three,
  the builder ready.
- Claude: **Contribute is a short page and a `CONTRIBUTING.md`.** The page had grown to four sections (setup, module
  layout, first pull request, test before you flash, house rules) typed into the HTML, and nothing in the repository
  said it to someone arriving from GitHub. That text moves, unchanged in substance, to `CONTRIBUTING.md` (the file
  GitHub shows on new pull requests); the page keeps the invitation, three buttons (How to contribute, the checklist,
  Issues) and the four rules in a line. The web page lost about 4 KB. Checked: the page loads and links the file.
- Claude: **the overview's figures are computed, not typed.** The number of modules, "X/Y played on a real G1" (the
  modules that are not marked `real_g1`, i.e. G1-Emu only), the sentence "all N modules have played in one build" and
  the free type numbers (new `free` in `bundle.json`, from `modules/registry.json`) now come from the bundle, so
  adding a module or claiming a number changes the page with no edit to it. No database: the data was already in
  the bundle, rebuilt on every deploy. The stat lost its hard-coded date. Checked: headless Chromium shows
  13/13, "all 13 modules", "5 type numbers are still free (93, 109, 116, 119, 122)" and the builder ready.
- Claude: **the site's sidebar goes from 14 entries to 8.** The four short guides (First patch, Connect NME to G1-Emu,
  Clock & reset, The Nord Modular G1) sit behind one **Guides** entry that lists them; **Compare** is a link on the
  module library; **Links** is a section of **About** (which also links the changelog). Every old address still works
  (`#/links` opens About; the others keep their page and light up their parent entry). The overview's builder tile no
  longer says "a ROM for the emulator and an update for a G1". Checked: all 16 routes load in headless Chromium with
  the right entry lit and "The builder is ready"; every external link in the site and the docs answers (18 checked).
- Claude: **the page and the install guide say which file is for what.** The OS update is for G1-Emu and a real G1
  and loads only through update mode (G1-Emu: Settings > OS... > Update mode; a real G1: Shift + Store at power-on,
  then NME's Update Synth OS); the ROM is for G1-Emu alone and loads from Settings > ROM > Choose... A table at the
  top of `docs/INSTALL.md` (which the site renders) and the two download boxes spell it out; the README follows.
  `CLAUDE.md` no longer says NME's layer is local: it is in NME's `main`. Checked: the page loads.
- Claude: **the whole-ROM download is back** (Javier: the ROM does work in G1-Emu: it shows the MOD badge once G1-Emu
  restarts with it; I had taken it out on a wrong reading). The page again gives the OS update first and the ROM
  second, with where each goes (the ROM: G1-Emu's *Settings > ROM > Choose...*, which now restarts with it,
  `G1-Emu` 958713f; not for NME's Update Synth OS). `ROADMAP.md` keeps only the G1-Emu build with more modules and
  expanded memory. Checked: the page loads.
- Claude: **the web builder gives only the OS update.** The whole-ROM download is gone from the page: it only booted
  G1-Emu, it was the file that got mixed up with the OS update, and a G1-Emu build with more modules and an
  expanded memory is not built yet. That is now `ROADMAP.md`. When there is no update image the page says why and
  offers nothing; `docs/INSTALL.md` follows (G1-Emu in update mode takes the same file as a real G1; the ROM way
  is `./run-g1emu.sh` from a clone). Checked: the page loads.
- Claude: **(earlier today) one file for G1-Emu and a real G1.** The builder now offers the OS update (`…-os.bin`) as *the*
  download: G1-Emu put in update mode takes it through NME's Update Synth OS exactly like a real G1, so a ROM of
  its own was only a second file to mix up (it was: a whole ROM went into Update Synth OS and was refused). The
  whole ROM stays, folded away as "only if you boot G1-Emu from a ROM file", and becomes the main download only
  when there is no update image (too many modules, or a module only G1-Emu has), with the reason beside it.
  `docs/INSTALL.md` says the same. Checked: the page loads ("The builder is ready"); the show/hide logic was
  not clicked through by an automated run.
- Claude: **the builder's two downloads say which is which.** A whole ROM (512 KB, `…-rom.bin`) went into NME's
  Update Synth OS instead of the OS update (`…-os.bin`) and was refused as too big: the page listed the ROM
  first and gave no hint where each file goes. The OS update (for a real G1, what NME's Update Synth OS takes)
  is now first, the ROM is labelled "for G1-Emu only" with that warning. File names unchanged, so the guides
  still match. NME's own message for a whole ROM now says the same (`Animatek-NME` 795d8c3).
- Claude: **fix: the web builder did not load** ("can't access property textContent, add is null"). The compare
  view, added earlier today, reuses the `mcard` class, and the sync of the "+" buttons walked every `.mcard`
  expecting each to have one; the compare cards have none, so `init()` died before the builder was ready. It now
  walks only the library's cards (`#mcards .mcard`). Checked: headless Chromium on `#/builder` went from "The
  builder did not load" to "The builder is ready."
- Claude: **a Discord link** to the G1-Mods channel, in the sidebar's Community group and on the Links page
  (the same `https://discord.gg/CMw5mbWe58`).
- Claude: **a changelog page and a compare view**. The changelog (`#/changelog`) renders `CHANGELOG.md` like the
  guides; the compare view (`#/compare`) shows any two modules side by side (picture, tags, summary, ports, controls).
  Both are in the nav. Rendering the long changelog at 360 px exposed a 15 px overflow, fixed by letting `.shell`'s
  column shrink (`minmax(0, 1fr)`) and `.guide` break long tokens (`overflow-wrap: anywhere`). The Spanish version
  stays a separate, later job. Checked in headless Chromium at 360 px.

## 2026-10-28

- Claude: **sharing and finding**. Open Graph and Twitter cards with a 1200×630 preview image (`web/og.png`,
  made with the site's colours), page titles and descriptions that follow the route (a module's name and summary, a
  guide's own title), and a fuller LINKS page: Animatek's **YouTube** and the **Nord Modular Editor**, the
  community's online patch archive (nordmodular.com, named in the plan, no longer answers). The `#/module/<folder>`
  addresses stay as they are. Checked in headless Chromium: the title and description change per route and the two
  new links are on the page.
- Claude: **more on each module page**. Each example `.pch` now says what it does, not only its file name
  (`patch_notes` in `module.json`, written for all 15 patches, shown under the link); a **video slot** per module
  (`video` in `module.json`, a YouTube embed, empty until Javier has one); and **image captions** (`image_captions`)
  so a second panel picture can be labelled (the thumbnails already switch). The texts flagged as "read from the
  code, not played" were re-checked against G1-Emu: the Mix1-1A chain adds its channel (the chained output is 6 dB
  over one channel, and Off leaves the chain passing) and the Note Out's Note (0 units is E4, +12 an octave) and
  Gate thru are as written — `check_mix1_1a.py` and `check_note_out.py` pass, nothing changed. Looked at in headless
  Chromium at 360 px.
- Claude: **usage guides under Learn**. Four new pages, each a `docs/*.md` rendered by `make_bundle.py` like the
  install and recovery guides: **First patch** (Turing Machine → Scale Quantizer → OscA, with a new
  `patches/turing-scale.pch`), **Connect NME to G1-Emu** (the safe way in), **Clock & reset** (how the G1's
  sequencers, the 5-Step Seq and the 8Counter stay in step, pointing at the existing `seq5-ctrlseq.pch` and
  `counter8.pch`), and a fuller **Nord Modular G1** page (history, the three models, how a patch runs on the DSPs,
  control vs audio rate). The Learn group in the nav now lists all six, `app.js` has the routes, and `make_bundle.py`'s
  `GUIDES` covers them. Checked in headless Chromium at 360 px (all six render, no overflow, nav highlights); the new
  patch played in `g1patchtest` (output 1, the pitch stepping as the Turing clocked).
- Claude: **one copy of each guide**. The install and going-back pages lived twice — in `web/index.html` and in
  `docs/INSTALL.md` — and had already drifted. The web now renders them from the Markdown: `docs/INSTALL.md`
  (install, no longer carries the going-back part) and the new `docs/RECOVERY.md` (going back & fixes) are turned
  into HTML by `web/make_bundle.py` (Python-Markdown; tables get the site's scrolling wrapper) and carried in
  `bundle.json` under `guides`; `app.js` fills the two pages, whose sections in `index.html` are now empty. `README.md`
  points at both, and the Pages workflow installs `markdown`. Checked by building the bundle and in headless Chromium
  at 360 px: both pages render with their headings, the "Experimental" notice and the fixes table, and neither overflows.
- Claude: **the module page no longer overflows a 360 px phone**. `.mlayout`'s mobile breakpoint was
  `grid-template-columns: 1fr`, which is `minmax(auto, 1fr)` and would not let the column shrink below the controls
  table's min-content, pushing `main` and the sidebar to 412 px and the page into a sideways scroll. It is now
  `minmax(0, 1fr)`, so the table scrolls inside its own `.tablewrap`. Checked in headless Chromium at 360 px: every
  route stays 360 px wide and the controls table scrolls; desktop is unchanged.
- Javier and Claude: **`WEB-PLAN.md`**, the written plan for what is left on the web (check the live site, one copy of
  each guide, usage guides, more on module pages, sharing, later ideas).
- Javier and Claude: **text for every module's page** (`about`, `usage`, `notes`, and `credits` on the Random) in the
  13 `module.json`, written from each `.asm` header and `PORTING.md`; and the page's button now **adds or removes
  the module from "My build"** (it followed the builder's ticks, as the cards' + do) instead of only linking to the
  builder. Checked in headless Chromium at desktop and phone widths; `tests/check_insert.py` OK.

- Javier and Claude: **the 13 module panel pictures** (Javier's NME captures) are in each
  `modules/<name>/images/panel.png`; the web shows them on the cards (whole, not cropped) and on each module's page.

- Javier and Claude: **a page for every module** (`#/module/<folder>` on the web): picture, data sheet (type, kind,
  version, author, licence, real-G1 status, DSP/memory load), ports and lights, controls with range and default,
  example patches and the next/previous module. Ports, controls and load are read from each `nme-modules.xml`
  by `web/make_bundle.py`; pictures go in `modules/<name>/images/` (the first is the panel) and optional text
  (`about`, `usage`, `notes`, `credits`, `status`) in `module.json` (`modules/README.md`). Without a picture the
  page shows the generated panel. Checked in headless Chromium.

- Javier and Claude: **Patreon and Donate moved to the sidebar's foot** (where the theme button was), and the
  **theme switch is a sun/moon icon in the top bar**, light or dark (it follows the system until it is clicked;
  the choice is remembered). On phones the two links sit at the end of the menu strip. Looked at in headless Chromium.
- Javier and Claude: **Patreon and Donate (PayPal) buttons in the top bar**, right of the "OS 3.03 → 3.09" badge
  (the same PayPal link as the repo's GitHub Sponsors), and the PayPal one in the Links page. Looked at in headless
  Chromium at desktop and phone widths.
- Javier and Claude: **the module library has a + on every card** to add the module to the ROM (it
  ticks the builder's box, so both stay in step), a bar with the count, Add all / Clear and a link to the
  builder, and a "My build" box in the sidebar. New **Contribute** page (set up to develop, how a
  module is laid out, the limits, a first pull request step by step, testing before flashing, house
  rules), shaped after elekloader's contributor pages and written for this repo. Checked in headless
  Chromium; the click path itself was not exercised.
- Javier and Claude: **the web is redesigned as a small site**, Modwerk-like in layout and Animatek's in colour
  (blue `#2C7FFF`, Inter and JetBrains Mono, dark and light, a theme button): a sidebar (a strip on phones),
  search, an overview, a **module library** with cards and a kind filter, the builder (unchanged logic), the
  install and way-back guides, a page on the Nord Modular G1, and a **links page** driven by the `LINKS` list at
  the top of `web/app.js` (add a row to add a link). Checked in headless Chromium at desktop and phone widths.

## 2026-10-27

- Javier and Claude: **the web builder is live on GitHub Pages** at
  <https://animatek.github.io/G1-Mods/>: a Pages workflow (`.github/workflows/deploy-pages.yml`)
  packs `web/bundle.json` in CI from the committed DSP caches (`out/dspasm-*.json`, now in git)
  and deploys `web/`. The repo is public. README and `CLAUDE.md` say so.
- Javier and Claude: **the web builder links to the repository, G1-Emu and Animatek NME** — now in the
  header, restyled to Animatek's look (blue `#2C7FFF`, Inter, the Animatek logo).
- Javier and Claude: **the warning colour is rose** (`#e11d48`) instead of orange, in the notice
  ("Experimental on a real G1") and the module warnings.

## 2026-10-26

- Claude: **`docs/INSTALL.md`**, the install guide: build, G1-Emu, a real G1 with NME's update,
  the way back with Clavia's 3.03b updater, and what each failure looks like. **PORTING.md,
  "Before publishing"**: what is left, in order (G1-Emu's RAM noise, NME's image limit, the
  guide, a beta, publishing together, Modwerk, the 3.03b). Linked from the README and the page.
- Javier and Claude: **all 13 modules in one build play on the real G1**: `os-all.bin` (packed,
  Note Out guarded) booted and everything worked. Kept in `Roms/works-on-real-g1/all-os.bin`.
- Javier and Claude: **Note Out works on the real G1** with the guarded scan: Note Out alone
  booted and its notes came out of the MIDI OUT. Every module has now played on the hardware.
  Its "G1-Emu only" mark is gone from `module.json`, README and the web page.
- Claude: **Note Out's scan guarded against power-on garbage**: a module pointer is followed only
  if it lies in RAM, is even, and its section's DSP is 0-3 (the likely reason it hung a real G1:
  G1-Emu's RAM starts at zero, a real one's does not). Checked in G1-Emu (`check_note_out.py`);
  not yet on the hardware (`Roms/tests/noteout-os.bin`). The web page marks modules that fail on
  a real G1 (`real_g1` in `module.json`): Note Out shows a warning, starts unticked, and with it
  ticked the page gives the G1-Emu ROM only.
- Javier and Claude: **twelve modules play on the real G1**: every one but Note Out, packed
  (`all-but-noteout-os.bin`), booted and played; so the unpacker works on the hardware. The full
  set had hung twice: **Note Out hangs a real G1** at power-on (its main-loop hook, cause open).
  README and the web page say so. `Roms/works-on-real-g1/` keeps only the images that booted
  on the hardware.
- Claude: **all 13 modules fit an OS update, packed**: `tools/lz.py` packs the package (LZSS)
  when it does not fit as it is, and `tools/unlz.s` (66 bytes of 68k, `tools/unlz.m68k`)
  unpacks it at boot from the flash. 14,896 bytes into 5,718. Builds that fit as they are do not
  change (the FlipFlop one is byte for byte the one that played on the real G1). `run-nme.sh`
  now runs NME's mods build from `~/.local/share/Animatek/G1-Mods/` (it was in a temporary folder).
  Checked: every module's test on the packed `all` build in G1-Emu; the packer round-trips.
- Javier and Claude: **the FlipFlop plays on a real G1**, the first module of ours on the
  hardware: `flipflop-os.bin` (new layout) installed with NME's update, booted, NME offered the
  module and a patch of Javier's played with its LED. Before it, Clavia's factory OS alone
  (385,024 bytes) booted the same way. README and the web page now say "experimental on a real
  G1" instead of "does not boot".
- Claude: **the package now fits an OS update** when it is up to 8,140 bytes: stored right after
  Clavia's OS (`$15DFE0`), the bootstrap at `$15FFAC` copying it from the flash's copy of the
  image. Bigger builds (all 13 modules, 14,896 bytes) keep the old layout, G1-Emu only. The
  module tests take `G1MODS_BUILD` to build a chosen set. NOTES.md, "The first real G1". Checked:
  the `all` ROM unchanged byte for byte; every module's test passes on new-layout builds, in
  three groups; the 8 KB measured untouched at boot in `g1boot` first.
- Claude: **the first real G1: our OS does not boot there.** `Roms/os-all.bin` went into Javier's
  G1 with NME's *Update Synth OS*; it shows its version and hangs. Clavia's 3.03b went back the
  same way (`Roms/clavia-original/clavia-3.03b-os.bin`, the capture unpacked) and the G1 is fine.
  README and the web page now say a real G1 does not boot it; NOTES.md, "The first real G1",
  lists what to look at.
- Claude: **why an update failed: the boot ROM's utility erases sectors 0-5 only** (ROM `$55C4`,
  the loop at `$5894`), so an OS image holds at most 393,184 bytes; ours were 458,716, written over
  sector 6 unerased (fine while it was blank, a Write Error once our package was there).
  `g1update.py fromrom` now cuts the image at its last byte in use and refuses one over that;
  `run-g1emu.sh` and the web builder still give the ROM for G1-Emu and say why there is no OS
  image. The package (at `$166574`, past the limit) has to move before any build can go into a
  real G1. NOTES.md, "The first real G1". Checked: Clavia's factory OS gives 384,992 bytes; every
  build is refused with its size; the web builder (Pyodide) returns the ROM and the reason.
- Claude: **a web builder, on this computer** (`web/`, `web/serve.sh`): pick your 3.03 ROM, tick
  modules, get the ROM for G1-Emu and the OS update image, all in the browser. It runs the same
  Python through Pyodide 0.26.4: `patch_rom.py`'s work is now a function, `patch()`, that both
  call, and `web/builder.py` wraps it with `g1update.from_rom`. `web/make_bundle.py` packs the
  tools, the modules and their assembled DSP code into `web/bundle.json` (ignored). Each
  `module.json` gains a `summary`, the README's line. Checked: under Pyodide (Node), every module
  gives `Roms/rom-all.bin` and `Roms/os-all.bin` byte for byte, flipflop+mux8 gives the command
  line's ROM, no module is refused; the page loads the builder in headless Chromium.
- Claude: **the builds, in one place: `Roms/`** (ignored, as before). `rom-all.bin` (G1-Emu),
  `os-all.bin` (the same OS as an update image), `flash-all.bin`, Clavia's 3.03b update kept as
  the way back in `clavia-original/`, and the earlier experiments in `old/`; they were all mixed
  in `out/`. `run-g1emu.sh` now builds into `Roms/` and rebuilds the OS image with the ROM, so
  both stay in step. README, "Where the builds are". Checked: rebuilding both from G1-Emu's ROM
  gives the moved files byte for byte (13 types).

## 2026-10-25

- Claude: **`g1update.py fromrom`**: the OS a ROM built by `patch_rom.py` carries, as an update
  image, so a G1-Mods build goes into a flash like any OS (NME's Device > Update Synth OS, or
  `g1update.py build`). The ROM's OS runs to its end, 0x73800 bytes, more than a flash holds;
  past `$16FFE0` it is all $FF in the rack's 3.03 ROM and in our builds (they end at `$169FD7`),
  so it is cut there, and a build that went past would be refused. Checked: `out/rom-all.bin` (13
  types) gives a 458,716-byte image that differs from the factory OS in the modules' 14,763 bytes;
  NME (branch `mods-layer-2`) installed it into G1-Emu in update mode, the OS kept was that image
  byte for byte, and after the restart G1-Emu said 3.09 and NME offered the modules (Javier).
- Claude: **the OS update protocol, solved, and `tools/g1update.py`**, which builds the MIDI
  stream that installs an OS into a G1's flash (`build`) and turns a recorded one back into its
  image (`unpack`): messages 00/70/71/73, the update utility's 8-to-7 packing and its byte
  scrambling, read from the boot ROM and from a capture of Clavia's 3.03b updater in G1-Emu.
  NOTES.md, "The update protocol". Checked: the capture unpacks into the 3.03b image byte for byte
  with its checksum; `build` on that image gives the updater's messages byte for byte but the
  last one's padding; and our stream, sent with `aseqsend -i 60` (3 min 27 s), was taken by G1-Emu
  in update mode, which answered the checksum as right (`F0 33 00 06 7F F7`).

## 2026-10-19

- Claude: **Note Out: the module after it ran on its data** (found by Javier: a second NoteSeq
  stood still, a ClkDivFix added live silenced the MIDI). Its DSP code left r3 at its own X
  words; it now moves it past them, as every module must. And a Gate thru output. Checked:
  `check_note_out.py` with a new case (an LFO after it into Note: the notes follow it), a patch
  with two NoteSeqs (the second steps), a ClkDivFix added live (the MIDI goes on).
- Claude: **type 60, Note Out**, after the G2's NoteSend: Note and Gate in, Chan and Vel; a note
  on at Gate's rising edge, its note off at the falling one, out of the G1's MIDI OUT. The DSP
  packs the gate's edges and the note into one X word (`noteout.asm`); a 68k routine of ours,
  the first in real assembly (`noteout_poll.s`, GNU as for the CPU32 in Digitakt-Mods' Docker
  image: `tools/m68kasm.sh`), takes the OS's main loop's first call (`Build.redirect_call`),
  finds the modules by their type a few pointers a turn, reads each word and queues the notes
  where the OS's own note senders do. NOTES.md, "Type 60: Note Out". Checked:
  `check_note_out.py` in G1-Emu (an LFO into Gate gives `90 40 64` / `80 40 40`; a Constant of
  +12, Chan 3, Vel 90 gives `92 4C 5A`; Chan changed live; nothing without the module), and
  every module's test and `check_insert.py` pass with it built in (`check_mark.py` and
  `check_nme_data.py` read NME's `mods-layer` branch, not checked out).
- Claude: NOTES, flashing a real G1: **Shift + Store at power-on enters the MIDI update mode**,
  confirmed by Javier on his G1, so a bad OS of ours has a way back; and Shift + Patch/Load
  boots the ROM's factory OS (tried too): two ways back from a bad OS.
- Claude: NOTES, **an OS update keeps the patch banks** in G1-Emu: Clavia's 3.03b updater over a
  flash with the factory OS, then a plain restart; the banks' bytes compared with a copy taken
  before, unchanged.
- Claude: NOTES, **Clavia's 3.03b flashed over itself on Javier's real G1**: the whole procedure
  (Shift + Store, Safe (Slower), the G1's own Store to confirm), as the rehearsal before an OS of
  ours.
- Claude: NOTES, **a MIDI Out module as the G2's** (idea): how the G2's NoteSend works (a DSP
  mailbox the CPU polls). Then read in the G1's OS: the MIDI-out sender and its queues, the
  keyboard model's unused note senders, and why the lights' poll does not do for notes (active
  slot only, with an editor); the plan, a poll of our own from the main loop. Testing is ready:
  G1-Emu's plugin now has the MIDI OUT as its MIDI output (G1-Emu PR #79).

## 2026-10-18

- Claude: **a README**: what G1-Mods is and how it works, the twelve modules, the layout, how to
  try it, who is responsible for what, firmware and rights, licence (GPLv3, the `LICENSE` file
  added, as G1-Emu's) and credits (Gearmulator), from PORTING's notices agreed with Javier on
  2026-10-17. On GitHub as `animatek/G1-Mods`, private for now.

- Claude: **the mark**: every build with modules says version 3.09 in its IAm instead of 3.03
  (`VERSION_MARK`, one `move.b` at `$10B288`), so NME tells it apart synth by synth on
  connecting (after Javier: with several synths, a Clavia OS sits next to a modified one).
  Clavia's editor 3.03 still connects to it (it takes 3.00-3.09). NOTES.md, "The mark". Checked:
  `tests/check_mark.py` boots both in G1-Emu (3.03 and 3.09, NME looking for 9); the `all` ROM
  differs from before in that byte only.

- Claude: **NME's layer**: `tools/make_nme_data.py --layer <NME's data>` writes
  `mods-modules.xml` and `mods-theme.xml`, the modules alone, which NME's `mods-layer` branch
  loads on top of Clavia's files and offers only to a synth ticked "OS with G1-Mods modules" in
  MIDI Setup (per synth, after Javier: with several synths, a Clavia OS sits next to a modified one).
  `tests/check_nme_data.py` now checks that layer as it is on disk (and that it is not stale),
  and that NME's ParameterEncoder has no case of its own for the types (their widths come from
  data). `run-nme.sh` builds from `mods-layer`. Checked: `check_nme_data.py` passes, 12 types.

- Claude: **one folder per module** (`modules/<name>/`: `module.json`, `build.py`, its DSP code,
  NME's entries whole, its test and patches) and **a registry of types**
  (`modules/registry.json`), steps 1 and 2 of PORTING's "Next: opening it up". What every build
  uses moved to `tools/g1rom.py`; `patch_rom.py` reads the folders, and takes a list of them
  (`flipflop,mux8`) as well as an experiment; `make_nme_data.py` places each folder's entries
  (928 lines to 53; Mix1-1A's entry, cloned from the Mixer (3)'s, now written whole). Checked:
  the four ROMs (`all`, `stringtest`, `audiotest`, `mixer3-silent`) and NME's two files come out
  byte for byte as before, and `tests/run_all.py` passes in G1-Emu.

## 2026-10-17

- Claude: `PORTING.md`, open and free for good: nothing of the mods exclusive to Patreon or paid,
  Gearmulator credited everywhere (Javier).

- Claude: `PORTING.md`, "The builder and the catalogue": a Modwerk-like site building in the
  browser from the user's own OS, one C++ core (WebAssembly and NME), NME showing the mods only
  with a modified OS, and who is responsible for what: tested only on the emulator, each owner
  responsible for their G1, no hardware support, community modules in their authors' repos and
  linked after a review, with draft notices (agreed with Javier).

- Claude: `PORTING.md`, "Next: opening it up": a folder per module, a type registry, GitHub, the
  builder in NME (agreed with Javier).

- Claude: `PORTING.md`, the modules asked for after the first post, in one entry.

- Javier (Claude wrote it down): **the ROM with the package at `$1C6000` works**, played in
  G1-Emu.

- Claude: **more room for the package**: it runs from `$1C6000` (136 KB the OS never touches,
  found by replaying NME's 2.1 MB session with the RAM filled with a pattern) and is stored in
  both 19 KB runs of the OS image, copied by a 52-byte bootstrap: 38 KB in all, 24 KB left (was
  under 900 bytes). The 97 KB after the old room are OS buffers, not free. Checked: all tests
  pass; a ROM split over both runs by force plays bit for bit as the normal one. `NOTES.md`,
  "More room".

- Claude: `PORTING.md`, the Osc String next to the G2's (no pluck of its own, Cent and KBT): add
  Cent and KBT to ours, keeping Trig and Exc (Javier likes ours).

- Javier (Claude wrote it down): **the Osc String works**, played in G1-Emu.

- Claude: **type 56, Osc String** (`dsp/string.asm`), a plucked string (Karplus-Strong), the
  first audio-rate type: `audio_type` and `write_audio_x_routine` (checked first on a VCA, the
  `audiotest` experiment), a 1,024-word line the code clears itself, the period from Note and
  Pitch by a cubic and shifts, Damp's delay taken from it (`damp_routine`). NME `g1-mods`
  `93d31ca`. New `tests/check_string.py`: in tune within a cent from A1 to A5, from the keyboard,
  at any Damp; all tests pass. Under 900 bytes of room left; six free types.

- Claude: `PORTING.md`, the builder picks among the new modules only (Javier); swapping all the
  G1's modules for the G2's noted as not recommended, and why.

- Claude: `PORTING.md`, Javier's idea of an OS builder (pick the modules, a bar for the room
  left, build from the user's own OS), with the rules it needs.

- Claude: `NOTES.md`, starting the String: **only 2.3 KB of room for code are left** (the package
  runs from 14 KB the OS never touches; the eleven types take 12 KB), how the OS writes a
  parameter to a module's audio X (`$10C4B0` and `$10C248`), and the G1 Delay's memory as the
  measure of a string's buffer. `PORTING.md`: room for code as the second limit.

- Claude: **type 55, Envelope** (`dsp/env.asm`): the G2's ADDSR, H, D and AHD from one engine,
  Gate/Trig, Attack, Decay 1, Level 1, Decay 2, Sustain, Release, Env and End. NME `g1-mods`
  `8bee1f9`. New `tests/check_env.py` (levels, release time to a sample of the model, End, Trig)
  passes; all tests pass. Seven free types left.

- Claude: **type 42, Level** (`dsp/level.asm`): the G2's ModAmt, MinMax, T&H and WindSw in one
  module with a Mode selector, A, B, Out 1, Out 2, Amount, Lo and Hi. **The Random gets a Bi/Uni
  button** (Javier), its seventh parameter. NME `g1-mods` `fba49d5`. New `tests/check_level.py`
  (every sample of each mode) and a Uni case in `check_random.py` pass; all tests pass. Eight
  free types left.

- Claude: **type 41, Bits** (`dsp/bits.asm`): the G2's BinCounter, ADConv and DAConv in one module
  with a Mode selector (Count, A>D, D>A) and all their connectors, Out, eight bits and eight LEDs.
  NME data in "Logic (mods)" (NME `g1-mods` `3a23de3`). New `tests/check_bits.py` passes;
  `bits.pch` starts in D>A for `check_insert.py`. All tests pass. Nine free types left.

- Claude: `PORTING.md`, ideas from Javier's first tries: the Random's range and a Uni/Bi button
  to check, one NME and one G1-Emu that tell the modified OS by themselves, and the mods tabs
  under their family's.

- Javier (Claude wrote it down): **the Random's Poly works**, checked by ear in G1-Emu: each voice
  plays its own sequence.

- Claude: **type 6, Random** (`dsp/random.asm`): the G2's randoms in one clocked module, Clk, Rst,
  Out, Trig, with Seed, Poly (a seed per voice: the Seed routine gets the voice), Step, Edge,
  Prob and Length. NME data in "LFO (mods)" (NME `g1-mods` `5847ad1`). New
  `tests/check_random.py`: the values match a Python model of the module one by one; Length, Rst,
  Prob, Step and Edge checked; Poly by ear only. All tests pass. Ten free types left.

- Claude: `PORTING.md`: the plan for the free types, revised with Javier: the switches go into
  the Mux8-1's type and the G2 mixers into the Mix1-1A's, so four new types cover the small
  families and seven are left for big modules (oscillators, effects), one a type.

- Claude: **the Mixer Inv (119) and the Noise S&H (122) are out**, to free their types (Javier:
  the first was a test, the second is easy to patch with G1 modules). Their code, notes and tests
  stay in git history; `tests/mixer-demo.pch`, `noise-sh.pch` and `check_noise_sh.py` go.
  Eleven free types now. `PORTING.md` has the plan agreed with Javier: a type per family (Random,
  Switches, Conversion, Level, Envelopes, G2 mixers, one big oscillator and one effect, three kept
  back) and virtual modules in NME (one type, several panels), to do.

- Claude: **type 101, Mux8-1** (`dsp/mux8.asm`): the G2's Mux8-1 and Sw8-1 in one type, In 1–8,
  Ctrl, Out, a Sel knob that Ctrl adds to (8 units a step) and eight LEDs. **Found: the G1 has
  128 types and only nine are left free** (6, 41, 42, 55, 56, 60, 93, 109, 116); 127 is Clavia's
  PolyAreaIn and 128 does not exist. `FREE_TYPES` in `patch_rom.py`, which refuses any other;
  `PORTING.md` says how to spend them. NME `g1-mods` `c7980d6`, `60c29ca` (its mods test knew only
  119 and above). New `tests/check_mux8.py` passes; all tests pass.

- Claude: **type 126, 8Counter** (`dsp/counter8.asm`), the G2's: Clk, Rst (as the 5-Step Seq's,
  so it keeps in step with the G1's sequencers), eight outputs, one high a step, and eight step
  LEDs. NME data in "Logic (mods)" (NME `g1-mods` `0fdcd0c`). New `tests/check_counter8.py` (every
  sample against a model of the counter, Rst included, and the step LEDs) passes; all tests pass.

- Claude: **type 125, Scale Quantizer** (`dsp/quant.asm`, Javier's idea, after JW-Modules'
  Quantizer): In, Out, Root (C..B), Scale (16 by name) and Octave (−4..+4). A table per scale
  written by the Scale routine (`write_table_routine`, `Param(table=)`). Found on the way: 0 at a
  pitch input is an E, and n2 is not free between modules. NME data in "Control (mods)" (NME
  `g1-mods` `3f849f8`). New `tests/check_quant.py` (every scale, sample by sample) passes;
  `check_nme_data.py` checks the scale names; `check_turing.py` reads only whole Meters messages
  (the PC Port log cut one once). All tests pass.

- Claude: **the Turing Machine grows** (Javier): eight gate outputs, bits 0–7 while Clk is high
  (the Gate output goes: it was gate 1), a Scale knob for CV, and eight LEDs with the register's
  low byte, through the meter (`bits_routine`, `control_type`'s `bits`; NME `g1-mods` `led-array`
  with `bits="true"`). Height 5. `tests/check_turing.py` now also checks gates 1, 4 and 8, Scale
  64 and the byte in the Meters messages; all tests pass.

- Claude: **a meter carries 14 bits**, read in the OS's meter poll and sender (`NOTES.md`): the
  value routine's word goes out as two 7-bit values, so the Turing Machine's 8 LEDs fit in one
  module's meter. `PORTING.md`: a Mutator inside the synth, as an idea (the G1's morph already
  interpolates).

- Claude: **the Turing Machine's Prob is bipolar**, as the original's big knob (Javier: a 0..127
  knob locked at both ends confused): centre random, right locked, left the pattern inverted each
  pass; NME draws it from the centre (`value-64`, default 64). `tests/check_turing.py` updated
  and passing. `PORTING.md`: a bigger Turing Machine with the expander's outputs, as an idea.

## 2026-10-16

- Claude: **type 124, Turing Machine** (`dsp/turing.asm`), after Music Thing Modular's: Clk in,
  CV (the register's low byte as a level) and Gate (bit 0 while Clk is high) out, Prob, Length
  1–16 and Lock. Built with `control_type`; NME data in "Sequencer (mods)" (NME `g1-mods`
  `7f91264`). New `tests/check_turing.py` (repeats every Length with Prob 0 or Lock, inverted at
  the top, drifting at 64, the Gate) passes, and every other test; `check_insert.py` plays it
  too. Without its 8 LEDs yet.

- Claude: **the 5-Step Seq's Rst works as the G1's sequencers'** (Javier: the sequencers would
  not sync). Measured against a CtrlSeq on the same clock and reset: Clavia's Rst arms the
  sequencer and the next clock goes to the first step, and it starts on the last step; ours
  jumped to the first at the Rst edge, a step ahead. Now the same. `tests/check_seq5.py` plays
  both (`tests/seq5-ctrlseq.pch`, Rst between clocks) and they stay on the same step; all tests
  pass. `PORTING.md`: G2 patches on a G1, as an idea.

- Claude: **type 123, 5-Step Seq** (`dsp/seq5.asm`): Clk, Rst, Out and five bipolar knobs
  (−64…+63), after Buchla's five-stage sequencers, with a row of five step LEDs (a led-array on
  the OS's meter list, `$1169BA`, as the CtrlSeq's; `value_routine` and `connection_routine`'s
  `meter`). Built with `control_type`. NME data in "Sequencer (mods)". New `tests/check_seq5.py`
  (order, Rst, a knob live, the step LEDs) passes, and every other test with it;
  `check_insert.py` plays it too.

- Claude: **a control type is described once** (`control_type` and `Param` in `patch_rom.py`):
  DSP file, X words, parameters and LED, and the counts, parameter table and routines, `+$08`,
  connection routine and descriptor derived from them, instead of fields copied from a donor and
  fixed by hand (where the day's three bugs came from). The FlipFlop and the Noise S&H use it.
  New `tests/check_nme_data.py` (the OS and NME agree on each type's parameters, widths, inputs
  and outputs; it catches a changed maximum) and `tests/run_all.py`. All tests pass.

- Claude: **fixed patches breaking when a module was added live** next to a Noise S&H (Javier: the
  oscillators stopped, only clicks). The descriptor's word at `+$24` is the size of the module's
  record in the OS's RAM; the Noise S&H had CompareAB's (no parameters) with two, so the next
  record was written over its parameters. Now every type's is computed from its parameters.
  `tests/check_insert.py` (a FilterE added live to each test patch) passes, and so do the others.
  Found with G1-Emu's new `--add-module-at`, `G1_WATCH_PC` and `G1_RAMDUMP`. `NOTES.md`: a module's
  record.
- Claude: **fixed the Noise S&H's knobs doing nothing when turned** (Javier): before a live change
  the OS asks the type's `+$08`, and CompareAB's left `d0` as it was; now ClkDiv's (`clr.b d0`).
  Both tests gain a live case with G1-Emu's new `--param-at` (Range 1 → 5 octaves, Bi → Uni;
  FlipFlop D → RS) and pass. `NOTES.md`: how a parameter reaches the DSP live. `PORTING.md`: a
  Scope, as an idea.
- Claude: the Noise S&H's panel in NME gets a knob for Range next to its display (Javier: the
  display alone could not be changed). NME `g1-mods`.
- Claude: **Noise S&H gets Range (1–5 octaves) and Uni/Bi**, with parameter routines of our own
  (`param_routines`, `write_x_routine`); a semitone measured as one control unit at a pitch input.
  `tests/check_noise_sh.py` checks 1 and 5 octaves Bi and 3 Uni (spans, mirror, edges) and passes;
  so do the FlipFlop's and the Mix1-1A's. NME `g1-mods`: a display for Range and a button for
  Bi/Uni.
- Claude: **type 122, Noise S&H** (our own: a sample and hold with its own noise, Out and Inv),
  `dsp/noise_sh.asm` on CompareAB. `tests/check_noise_sh.py` passes (Out changes on every edge and
  only there, 285 values of both signs in 288 edges, Inv its negation); the FlipFlop's and the
  Mix1-1A's tests still pass. NME's `g1-mods` branch has it, and now the Patch Mutator too
  (`mutator-g2` merged in, NME `b24fe26`).
- Claude: **the FlipFlop lights Q's LED**: a value routine reading Q through the DSP's host port,
  registered with `$116832` (the OS keeps one LED per module). `tests/check_flipflop.py` gains a
  sixth case (LED 0 on and off in the Lights messages, logged with G1-Emu's new
  `G1_PCPORT_LOG`); all pass. `make_nme_data.py`: the FlipFlop's panel laid out like the G2's, with
  the LED. `NOTES.md`: plain LEDs.
- Claude: **fixed the FlipFlop's NotQ sharing a word with the next module's output** (Javier: on
  the G2 demo the two outputs alternate; here one gave fast triggers unrelated to the clock). The
  descriptor's output count (`+$08`) was ClkDiv's 1; now 2. `tests/check_flipflop.py` has a fifth
  case, a Constant right after the FlipFlop, which stays constant now and changed with NotQ before.
  All cases pass, and the Mix1-1A's test too.
- Claude: **fixed the modified OS hanging on its second boot.** The package crossed `$70000` in
  the flash, where the patch banks start and which the OS formats on its first boot, erasing the
  registration routine. Now it is stored at `$166574`, inside the OS's sectors, and a bootstrap
  copies it to `$170000` at boot. Checked: three boots on the same flash, the old hanging flash,
  both module tests, and a replayed 2 MB NME session (package intact). `NOTES.md` corrected.
- Claude: with a fresh flash the G1-Emu window boots the G1-Mods ROM (checked by Javier), so the
  blank display came from the old `out/flash-all.bin` (kept aside). Noted in `NOTES.md` as an open
  problem to solve before a real G1.
- Claude: `patch_rom.py` writes the ROM under a temporary name and renames it, so an emulator
  starting while a test rebuilds it never reads half a ROM; `dspasm.py` keeps each source's
  assembled words in `out/` (keyed by its text), so a build without code changes does not load
  the index. Checked: the same ROM with and without the cache. Done while chasing a G1-Emu window
  that showed a blank display with the G1-Mods ROM (that ROM boots in `g1boot` and `g1patchtest`;
  the window's flash, `out/flash-all.bin`, was set aside to try a fresh one).
- Claude: **the FlipFlop is complete** (the G2's: D/RS Type, Clk, In, Rst, Q, NotQ), with DSP code
  written in assembly (`dsp/flipflop.asm`) and a small assembler (`tools/dspasm.py`) that finds
  encodings in an index of G1-Emu's disassembler. ClkDiv is the donor; the Type is written to X by
  a routine of ours; the connection routine is generated from the code's marks.
  `tests/check_flipflop.py` checks four cases (D, toggle, reset, set) and passes; so does
  `check_mix1_1a.py`. `make_nme_data.py` takes whole entries (the FlipFlop's). Also in `NOTES.md`:
  how a module's lights reach the editor (from the CtrlSeq), and the plan to flash a real G1;
  in `PORTING.md`: G1 and G2 sequencers compared, and new modules of our own (Noise S&H, 5-step
  sequencer, small reverb, Turing Machine). `tools/__pycache__` out of Git.
- Claude: `PORTING.md`, the porting checklist: every G2-only module and the G2 versions that do
  more than the G1's, with their DSP size in the demo, whether a real G1 can run them (the limit:
  each DSP has 4K program and 2K+2K data words, no external RAM, so long delays and the reverb
  are emulator-only) and their status; and the order proposed.
- Claude: `make_nme_data.py` puts each new type in "<donor's family> (mods)" ("Mixer (mods)",
  "Logic (mods)"), which NME's `g1-mods` branch lists right after the family in the module bar,
  the browser and the right-click Add Module menu (NME `8d72735`).
- Claude: **Mix1-1A gets its Ch 1 button** (mutes the channel, not the chain): parameter 1 to Y[0],
  9-word code with its own connection routine, and a parameter table of its own (`Level` 127,
  `Ch 1` 1). Found why a first try hung the OS: a parameter's width comes from its maximum (NME's
  `modules.xml`, the OS's `+$1C` table) and the two disagreed. `tests/check_mix1_1a.py` now checks
  both buttons too; all pass, and so does the FlipFlop's. `make_nme_data.py` replaces a type it
  made before instead of skipping it. `NOTES.md`: the button, the widths, and what the Lin/dB/Exp
  curves need.
- Claude: **type 121, Mix1-1A** (the G2's Mixer 1-1 A: one input with its level plus a chain
  input), on the Mixer (3)'s routines with code of our own and 1 parameter, 2 inputs, 1 output.
  `tests/check_mix1_1a.py`: same level as the Mixer (3) at 100, 64 and 0, +6.0 dB chained.
  `NOTES.md`: how a parameter reaches the DSP. `patch_rom.py` builds Mixer (3) variants with
  one function (`mixer3_variant`); `make_nme_data.py` can drop connectors and knobs.
- Claude: `tests/mixer-demo.pch`, the Mixer (3) and the Mixer Inv side by side on one oscillator:
  output 1 at −63.5 dBFS, output 2 silent (cancelled); with one input on the Mixer Inv it gives
  −69.5 dBFS, 6 dB under the sum. The two mixers work in one patch. Launchers for both apps in
  the maintainer's desktop (outside the repo), noted in `NOTES.md`.
- Claude: **type 120, a D flip-flop, works** (`NOTES.md`, "Type 120"): own DSP code and X data,
  CompareAB's entry with our descriptor and its connection routine patching the output at word
  17. `tests/check_flipflop.py` checks it in G1-Emu: Q changes 8 times for 8 crossings of D, each
  on a clock edge, and equals D at all 283 edges checked. `tools/patch_rom.py` rewritten: types
  are laid out from `$16FB80` and registered by one routine; experiment `all` (119 and 120).
  **Fixed** in type 119: the two nop-offset bytes after `+$24` were not copied (the next module
  of audio would have been placed 78 words away). `tools/make_nme_data.py` (replaces
  `make_modules_xml.py`) adds the types to NME's `modules.xml` and classic theme. `run-g1emu.sh`
  and `run-nme.sh` to try them by hand. `NOTES.md`, "How a module's data is loaded", from the
  loader.
- Claude: **the first new module type works.** `tools/patch_rom.py type119-mixinv` registers a
  type 119 (the Mixer (3) with input 1 inverted) with a hand-assembled routine hooked to the end of
  the registration list; `tools/make_modules_xml.py` writes a `modules.xml` with it for NME and the
  test bench. Checked in G1-Emu: the OS registers it (RAM dump), the battery measures it at
  −61.8 dBFS against −52.3 for the Mixer (3) (−9.54 dB predicted), and the original ROM refuses
  the same patch. `NOTES.md`, "The first new type: 119".
- Claude: `NOTES.md`, "The registration list": the boot routine that empties the 128 entries,
  the list of 110 `jsr` at `$10DC90` (ROM `$1A490`) with the type each one registers, what
  `$10DC42` does, and the ~15 KB the OS leaves untouched at the end of its RAM image
  (`$16FB7F`–`$1737FF`) for code of ours. Types 63, 65 and 77 are registered after all (the
  earlier note was wrong). Plan for the first new type. Checked by walking the list in the ROM and
  comparing a RAM dump after boot with the ROM.
- Claude: repo created, apart from G1-Emu so the emulator stays Clavia's OS untouched
  (`CLAUDE.md`: the rules). `NOTES.md`, "Module types in the OS", moved here from G1-Emu before
  it was pushed: one 48-byte entry per type at `$1C3B00`, filled by a registration routine per
  type; the counts of parameters, inputs and outputs; the DSP descriptor with the module's code;
  18 free type numbers. `tools/patch_rom.py` applies an experiment to a copy of the user's ROM;
  the first, `mixer3-silent`, gives the same ROM as the hand-made one the battery found silent
  (checked with `cmp`). `git status` shows no ROM.
