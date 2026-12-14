# Try `next`: what runs on a Nord Modular Key, in G1-Emu

From zombieFredrik, with Claude, 2026-12-14. **Not a pull request**: branch `next` of
`zombiefredrik/G1-Mods`, to pull and try in G1-Emu if you are curious. It is the source of the
images on Fredrik's Nord Modular Key (the R images, below). `CHANGELOG.md` has every change with what
it was checked with; `NOTES.md` and `PORTING.md` the why.

## Three folders side by side

| Folder | Branch | Fork |
|---|---|---|
| `G1-Mods` | `next` | `zombiefredrik/G1-Mods` |
| `Nomad2026` | `next` (your NME with our layer: the new modules' data and panels) | `zombiefredrik/Animatek-NME` |
| `G1-Emu` | `hang-tools` (`bench-tools` of PR #98 and one commit: `G1_REGPOISON`, `G1_HANGCHECK`) | `zombiefredrik/G1-Emu` |

G1-Emu builds as yours does (its `CMakeLists.txt`: JUCE from `../Nomad2026/JUCE`, your dsp56300 and
gearmulator clones); `cmake --build build --target g1patchtest g1gui`. Your `main` runs most of the
suite but not all: it has no `G1_FLASH_IN`/`G1_FLASH_OUT`, `G1_FLASH_CHIP`, `G1_FLASH_ERASE_MS`
(the store tests), and `bench-tools` alone has no `G1_REGPOISON`/`G1_HANGCHECK`.
G1-Emu's `Roms/` needs your rack ROM, `NORD-MODULAR-RACK-VER-3.03.BIN`, as always.

## The suite

    cd G1-Mods
    G1_REGPOISON=a5a5a5a5 G1_HANGCHECK=1 python3 tests/run_all.py

It should end `ALL OK`: 57 tests, every module's own, `system/panel`'s and the cross checks. Run that
way on 2026-12-14 in a fresh clone of the three folders, side by side as above (macOS; a little over an
hour at `nice 19`). It found one fault of ours that our own folders hid (`check_leds.py` looked for
NME under our folder's name), fixed on `next`.

`G1_REGPOISON` starts the 68k with every register at that value instead of 0 (a real G1's are
whatever they are at power-on: it found the start hang of 2026-12-13); `G1_HANGCHECK` stops a run
whose 68k loops in one place and says where. Without them the suite runs the same tests.

## The OS for a G1

    tools/patch_rom.py all+panel "<Clavia's 3.03b updater: the .exe, its zip or the image>" Roms/os-next.bin

No switches: since 2026-12-14 the defaults are what the Key runs (the shared parameter routines, the
type table at the top of the free RAM). Every module goes in. NME's *Device > Update Synth OS* puts it on a
G1; in G1-Emu, `os =` in its settings file. `./run-g1emu.sh` builds and starts G1-Emu with the modules
in its ROM instead.

NME: build `Nomad2026` on `next` as you build NME; it knows the new modules (names, panels, LEDs).
With G1-Emu running, it finds it on the MIDI ports as it finds a G1. (Not rerun in the fresh clone: the
suite and the OS build above were. On macOS `run-g1emu.sh` looks for the Linux binary; start
`G1-Emu.app` by hand there.)

## On hardware

Fredrik's Nord Modular Key has run these builds since 2026-12-13, and our modules have been played on
it by ear (Frame8's pair and Lorenz's gliding Rho not yet); in G1-Emu, 36 of his own patches sound on
them as on Clavia's 3.03b. Two faults showed only there and are
fixed on `next`: a word read where the OS means a byte (the start hang), and Lucy keeping a value in
r1, which Clavia's sample interrupt does not save (a DSP dead until power; `NOTES.md` has the rule).
The third, on 2026-12-14: the OS's tick interrupt writes a host command (`$C7`) to every DSP without
waiting, and once it replaced one of our reads. Our read waits a bounded time and only a LED missed a
step; Clavia's own read waits for ever, so with a module polling the DSP from the main loop (Note Out,
CCOut) the same race can stop a G1 until power, on any build. The fix (the read's commands with
interrupts off) is in R4 and on `next`; it is **not proven until it has held on the Key**, which the
emulator cannot show (its DSP takes a host command at once). Your own modules (Bits to TuringMachine)
have not been played on a Key yet. No rack has run this branch.

The R images (R1, R2, …, the start screen says `G1-Mods R4`) are built with `G1MODS_LABEL=R4`,
Fredrik's own banks (`G1MODS_WAVE_BANKS`, `G1MODS_SPEAK_PHRASES`, `G1MODS_HAT9_BANK`)
and `G1MODS_READ_DIAG=1` (a read that gives up prints which DSP and what on the display). A plain
build has none of the three: the factory banks, no label, no print. `next` with Lorenz's Rho glide
taken out builds R4 byte for byte that way; the first image built from `next` itself will be R5.

## Older branches

`frames-lab`, `more-modules`, `packer-only`, `merged`, `room`, `border`, `lorenz` are history: all of
it is in `next`. `cycles` (Source and Divider cheaper) and `animatek-panels` (a proposal for your
modules' panels, by the same house rules, NME's branch of that name beside it) stand on `next` and are
in no image.
