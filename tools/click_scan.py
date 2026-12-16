#!/usr/bin/env python3
"""Renders patches in the bench and reports clicks per output: one-sample jumps and second-difference outliers.

    tools/click_scan.py --os OS.bin [--xml out/nme-data/modules.xml] [--bench BIN] [--rom ROM] [--note 60] [--seconds 6]
                        [--skip 1.0] [--jump 0.25] [--d2 8] [--wavdir DIR] [--times 8] patch.pch|file.wav ...
(a .wav is scanned as it is, without the bench: --wavdir keeps a run's WAVs for that)

OS.bin is an OS image built by tools/patch_rom.py (the update's OS, as G1_OS takes it); the bench is G1_BENCH_BIN, else
G1-Emu/build under G1_EMU_BUILD or next to this repo, as the modules' checks find it; the ROM is G1-Emu's Roms/.

Each patch is played with G1_OS=OS (G1_REGPOISON, G1_HANGCHECK, G1_BOOTMS, G1_THREADS from the environment, with
this gate's defaults a5a5a5a5, 1, 8000, 0) and every channel of the WAV above -78 dBFS is scanned after --skip
seconds (the start and the note's onset are not what is looked for):
- jumps: samples where |x[n] - x[n-1]| is above --jump of the channel's peak (default 25 %).
- d2: samples where the second difference |x[n] - 2 x[n-1] + x[n-2]| is above --d2 times the median |d2| of the
  20 ms around it and above 2 % of the peak: a corner in the wave that its neighbourhood does not have (a step, or
  a sudden change of slope, smaller than a jump).
Events closer than 5 ms are one event (its length is shown when it is longer than 5 ms: a burst). A channel whose
events cover a fifth of the scan, or come faster than 15 a second (the median interval under 67 ms), is marked "dense": that is the wave's own shape (a saw's reset, a square's edges, a wrap, an LFO's
step), not a click; isolated events are what a click looks like. Exit code: 0 when no channel has an isolated jump or d2 event,
1 otherwise, 2 when a render failed (HANG, exit code), so it can become a gate part.
"""
import argparse
import os
import statistics
import subprocess
import sys
import tempfile
import wave

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def render(a, pch, wav):
    env = dict(os.environ, G1_OS=a.os, G1_MODULES_XML=a.xml)
    for k, v in (("G1_REGPOISON", "a5a5a5a5"), ("G1_HANGCHECK", "1"), ("G1_BOOTMS", "8000"), ("G1_THREADS", "0")):
        env.setdefault(k, v)
    r = subprocess.run(["nice", "-n", "19", a.bench, a.rom, pch, "--note", str(a.note), "--seconds", str(a.seconds),
                        "--wav", wav], capture_output=True, env=env)
    out = (r.stdout + r.stderr).decode(errors="replace")
    if r.returncode or "HANG" in out or not os.path.exists(wav):
        return None, out
    return read_wav(wav), out


def read_wav(path):
    w = wave.open(path)
    n, ch, sw, fs = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
    raw = w.readframes(n)
    a = [int.from_bytes(raw[i:i + sw], "little", signed=True) for i in range(0, len(raw), sw)]
    return fs, [a[c::ch] for c in range(ch)]


def events(idx, fs, merge_ms=5):
    """Sample indices -> events (first index, count, largest value's index), merged within merge_ms."""
    out = []
    for i in idx:
        if out and i - out[-1][1] <= merge_ms * fs / 1000:
            out[-1][1] = i
            out[-1][2] += 1
        else:
            out.append([i, i, 1])
    return out


def dense(ev, fs, seconds):
    """The wave's own shape: events that cover a fifth of the scan (a run of steps merged into one), or that come
    faster than 15 a second."""
    if sum(e[1] - e[0] for e in ev) > 0.2 * seconds * fs:
        return True
    if len(ev) < 4:
        return False
    gaps = [b[0] - a[0] for a, b in zip(ev, ev[1:])]
    return statistics.median(gaps) < fs / 15


def scan(x, fs, skip, jump, d2k):
    x = x[int(skip * fs):]
    pk = max(map(abs, x)) if x else 0
    if pk < 2 ** 10:                                # below -78 dBFS: silent (a 24-bit word's 2^-13)
        return None
    d1 = [abs(x[i] - x[i - 1]) for i in range(1, len(x))]
    jumps = [i + 1 for i, v in enumerate(d1) if v > jump * pk]
    d2 = [abs(x[i] - 2 * x[i - 1] + x[i - 2]) for i in range(2, len(x))]
    # the median |d2| of the 20 ms around each sample, in blocks of 5 ms (a running median per sample is slow)
    blk = int(0.005 * fs)
    meds = [statistics.median(d2[j:j + blk]) for j in range(0, len(d2), blk)]
    refs = [max(statistics.median(meds[max(0, b - 2):b + 2]), 1) for b in range(len(meds))]
    floor = 0.02 * pk
    out2 = [i + 2 for i, v in enumerate(d2) if v > floor and v > d2k * refs[i // blk]]
    return pk, events(jumps, fs), events(out2, fs), d1, d2


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    emu = os.path.join(R, "..", "G1-Emu")
    p.add_argument("--bench", default=os.environ.get("G1_BENCH_BIN") or os.path.join(
        os.environ.get("G1_EMU_BUILD") or os.path.join(emu, "build"), "tools", "patchtest", "g1patchtest_artefacts", "Release", "g1patchtest"))
    p.add_argument("--os", required=True)
    p.add_argument("--xml", default=os.path.join(R, "out", "nme-data", "modules.xml"),
                   help="NME's data with our modules (python3 tools/make_nme_data.py <NME>/data out/nme-data)")
    p.add_argument("--rom", default=os.path.join(R, "..", "G1-Emu", "Roms", "NORD-MODULAR-RACK-VER-3.03.BIN"))
    p.add_argument("--note", type=int, default=60)
    p.add_argument("--seconds", type=float, default=6)
    p.add_argument("--skip", type=float, default=1.0)
    p.add_argument("--jump", type=float, default=0.25)
    p.add_argument("--d2", type=float, default=8)
    p.add_argument("--times", type=int, default=8, help="event times listed per channel")
    p.add_argument("--wavdir", help="keep the WAVs here")
    p.add_argument("patches", nargs="+")
    a = p.parse_args()
    a.os, a.xml = os.path.abspath(a.os), os.path.abspath(a.xml)
    worst = 0
    with tempfile.TemporaryDirectory() as tmp:
        for pch in a.patches:
            name = os.path.basename(pch)
            wav = os.path.join(a.wavdir or tmp, os.path.splitext(name)[0] + ".wav")
            if pch.endswith(".wav"):                # a WAV rendered before (--wavdir): scanned as it is
                got, log = read_wav(pch), ""
            else:
                got, log = render(a, os.path.abspath(pch), wav)
            if got is None:
                print(f"{pch}: RENDER FAILED: {log.strip()[-300:]}")
                worst = 2
                continue
            fs, chans = got
            lines = []
            for c, x in enumerate(chans):
                s = scan(x, fs, a.skip, a.jump, a.d2)
                if s is None:
                    continue
                pk, jev, dev, d1, d2 = s
                parts = []
                for what, ev, val in (("jumps", jev, d1), ("d2", dev, d2)):
                    if not ev:
                        parts.append(f"{what} 0")
                        continue
                    n = sum(e[2] for e in ev)
                    if dense(ev, fs, len(x) / fs - a.skip):
                        parts.append(f"{what} {n} in {len(ev)} events, dense (the wave's shape)")
                        continue
                    worst = max(worst, 1)
                    off = 1 if what == "jumps" else 2
                    t = ", ".join(f"{a.skip + e[0] / fs:.3f}s ({max(val[e[0] - off:e[1] - off + 1]) / pk:.0%}"
                                  + (f", {(e[1] - e[0]) / fs * 1000:.0f} ms" if e[1] - e[0] > 0.005 * fs else "") + ")"
                                  for e in ev[:a.times])
                    parts.append(f"{what} {n} in {len(ev)} events: {t}{' ...' if len(ev) > a.times else ''}")
                lines.append(f"  out{c + 1} peak {pk / 2 ** 23:.4f}: " + "; ".join(parts))
            print(f"{pch}:" + ("" if lines else " silent"))
            for ln in lines:
                print(ln)
            sys.stdout.flush()
    sys.exit(worst)


if __name__ == "__main__":
    main()
