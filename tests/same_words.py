#!/usr/bin/env python3
"""Does a patch play the same words on two builds? For a module rewritten to cost less, not to sound different.

    tests/same_words.py old-rom.bin new-rom.bin patch.pch [g1patchtest's arguments: --note -1 --seconds 2 ...]

Plays the patch on both ROMs in G1-Emu's g1patchtest (two at a time, the file named the same for both: its
name goes to the synth and moves the timing) and compares the recordings, every output, word for word:
  identical                         the same 24-bit words from the first sample
  identical after a shift of n      the same words n samples apart on every output (after the first 50 ms)
  identical from t s                the same words from there to the end
  DIFFERENT                         with the levels' difference in dB and where the words differ
Exit code 0 for the first three.

What a comparison needs (NOTES.md, "Cheap DSP code"): a patch that follows no note (oscillators' KBT off,
"--note -1" or a note the patch ignores) and no knob turned while it plays: a note-on and a knob's word reach
the synth a sample or so apart on two builds, and a free oscillator's phase starts apart when its phase word
moves between X and Y. Two clocks have to come from one source (a ClkDiv of the ClkGen): Clavia's ClkGen and
its LFOs start hundreds of samples apart from build to build. The old ROM is the tree before the change,
built with tools/patch_rom.py (git worktree add, or a copy of out/rom-all.bin made before the first edit).
"""
import concurrent.futures
import math
import os
import struct
import subprocess
import sys
import tempfile
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN = os.environ.get("G1_BENCH_BIN") or os.path.join(os.environ.get("G1_EMU_BUILD") or os.path.join(ROOT, "..", "G1-Emu", "build"), "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest")
XML = os.environ.get("G1_MODULES_XML", os.path.join(ROOT, "out", "nme-data", "modules.xml"))
FS = 96000


def play(rom, patch, args, tmp, tag):
    d = os.path.join(tmp, tag)
    os.makedirs(d)
    pch, wav = os.path.join(d, "t.pch"), os.path.join(d, "t.wav")
    open(pch, "w").write(open(patch).read())
    env = dict(os.environ, G1_MODULES_XML=XML)
    env.setdefault("G1_BOOTMS", "8000")
    env.setdefault("G1_THREADS", "0")
    r = subprocess.run(["nice", "-n", "19", BIN, rom, pch, "--wav", wav, *args], capture_output=True, env=env)
    if r.returncode:
        raise SystemExit(f"{rom}: exit {r.returncode}\n{r.stdout.decode(errors='replace')[-600:]}")
    w = wave.open(wav)
    ch, raw = w.getnchannels(), w.readframes(w.getnframes())
    v = [int.from_bytes(raw[i:i + 3], "little", signed=True) for i in range(0, len(raw), 3)]
    return [v[k::ch] for k in range(ch)]


def main():
    old, new, patch, *args = sys.argv[1:]
    with tempfile.TemporaryDirectory() as tmp, concurrent.futures.ThreadPoolExecutor(2) as pool:
        fa, fb = pool.submit(play, old, patch, args, tmp, "a"), pool.submit(play, new, patch, args, tmp, "b")
        a, b = fa.result(), fb.result()
    n = min(len(v) for v in a + b)                       # (a run may be a frame longer than the other)
    a, b = [v[:n] for v in a], [v[:n] for v in b]
    rms = lambda v: math.sqrt(sum(x * x for x in v) / max(1, len(v)))
    live = [k for k in range(len(a)) if any(a[k]) or any(b[k])]
    name = os.path.basename(patch)
    if not live:
        print(f"{name}: SILENT on both")
        return 1
    levels = ", ".join(f"{rms(a[k]) / 2 ** 23:.4f}" for k in live)
    if a == b:
        print(f"{name}: identical, {len(live)} outputs x {n} words (rms {levels})")
        return 0
    differs = lambda i, sh=0: any(a[k][i + sh] != b[k][i] for k in live)
    # one shift for every output: windows of the busiest output, looked for in the other run
    k0 = max(live, key=lambda k: len(set(a[k][n // 2:n // 2 + 512])))
    packed = struct.pack(f"<{n}i", *a[k0])
    shifts = set()
    for at in (n // 3, n // 2, 2 * n // 3):
        window, i = struct.pack("<256i", *b[k0][at:at + 256]), -4
        while (i := packed.find(window, i + 4)) >= 0:
            if i % 4 == 0:
                shifts.add(i // 4 - at)
    skip = FS // 20
    for sh in sorted(shifts, key=abs):
        lo, hi = max(0, -sh) + skip, min(n, n - sh)
        if not any(differs(i, sh) for i in range(lo, hi)):
            print(f"{name}: identical after a shift of {sh} samples, {len(live)} outputs x {hi - lo} words (rms {levels})")
            return 0
    last = next((i for i in range(n - 1, -1, -1) if differs(i)), -1)
    if last < n - FS // 10:
        print(f"{name}: identical from {(last + 1) / FS:.4f} s, {len(live)} outputs x {n - last - 1} words (rms {levels})")
        return 0
    bad = [i for i in range(n) if differs(i)]
    runs = []
    for i in bad:
        if runs and i - runs[-1][1] < FS // 100:
            runs[-1][1] = i
        else:
            runs.append([i, i])
    db = ", ".join(f"{20 * math.log10((rms(b[k]) + 1e-9) / (rms(a[k]) + 1e-9)):+.4f} dB" for k in live)
    print(f"{name}: DIFFERENT: {len(bad)} of {n} samples in {len(runs)} stretches ("
          + ", ".join(f"{r[0] / FS:.4f}-{r[1] / FS:.4f} s" for r in runs[:8]) + f"); the levels {db} (rms {levels})")
    return 2


if __name__ == "__main__":
    sys.exit(main())
