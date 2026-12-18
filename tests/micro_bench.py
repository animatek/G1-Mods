#!/usr/bin/env python3
"""g1patchtest for the Micro Modular: a patch's four outputs measured on a synth that has two.

    G1_BENCH_BIN=tests/micro_bench.py G1_MICRO_REAL_BENCH=<g1patchtest with the Micro model> G1_MODEL=micro G1_OS=...

A module's check is written for the rack: its patches put what they measure on the four outputs (a 4 Output, a
2 Output set to 3/4, a 1 Output on 3 or 4) and read the bench's four channels. The Micro has Out 1 and 2 only, and its
OS (Clavia's own too) adds a patch's Out 3 and 4 into them: measured, an OscA on a 2 Output set to 3/4 plays on the
Micro's 1 and 2, and the bench's channels 3 and 4 then carry what the Micro's codec frame has there, which no jack
plays. So this runs the patch as the Micro plays it, twice when it uses Out 3 or 4: once with what goes to Out 3/4
muted (channels 1 and 2 are the patch's Out 1 and 2), once with what goes to Out 1/2 muted and Out 3/4's sent to 1/2
(its channels 1 and 2 are the patch's Out 3 and 4): the same patch both times but for parameter values (rewrite()). The bench is deterministic, so the two runs play
the same patch from the same moment: the four channels of the recording (--wav) and the report's "output n" lines are
put together from them, as a rack would have played it. A patch without Out 3/4 runs once; its channels 3 and 4 are
silence, as the Micro has no such jacks. Every other argument and variable goes to the real bench unchanged (the files
the second run would write again, G1_DUMP, G1_RAMDUMP, G1_HPTRACE and the like, only from the first).
Without G1_MODEL=micro it is the real bench, nothing changed.
"""
import os
import re
import subprocess
import sys
import tempfile
import wave

REAL = os.environ.get("G1_MICRO_REAL_BENCH", "")
FOUR, TWO, ONE = 3, 4, 5          # the output modules' types: 4 Output, 2 Output, 1 Output
SECOND_RUN_DROPS = ("G1_DUMP", "G1_RAMDUMP", "G1_HPTRACE", "G1_PCPORT_LOG", "G1_FLASH_OUT", "G1_LEDSTATE")


def sections(text):
    """[(tag, start, end)] of every [Tag]...[/Tag] block, in order."""
    return [(m.group(1), m.start(2), m.end(2)) for m in re.finditer(r"\[(\w+)\]\n(.*?)\[/\1\]", text, re.S)]


def rewrite(text, which):
    """The patch for run `which` (0: what goes to Out 1/2 plays there; 1: what goes to Out 3/4 plays on 1/2), and whether
    it uses Out 3/4 at all. Both runs get the same patch but for parameter values, so the OS takes, links and starts
    them alike, to the sample (a patch with a cable less is shorter and starts about a millisecond earlier: measured
    on counter8.pch, its steps 96 samples off a model run on the other run's clock): a 4 Output becomes two 2 Outputs,
    the one with its inputs 1/2 and a new one with its inputs 3/4, and in each run the 2 and 1 Outputs that do not play
    there are muted (their Mute), those that play there sent to Out 1/2."""
    blocks = sections(text)
    mods = [b for b in blocks if b[0] == "ModuleDump"]
    cables = [b for b in blocks if b[0] == "CableDump"]
    params = [b for b in blocks if b[0] == "ParameterDump"]
    names = [b for b in blocks if b[0] == "NameDump"]
    edits, uses = [], False
    for sec in range(min(len(mods), len(cables), len(params))):
        mlines = text[mods[sec][1]:mods[sec][2]].splitlines()
        kinds = {int(f[0]): int(f[1]) for f in (ln.split() for ln in mlines[1:]) if len(f) >= 4}
        outs = {m: k for m, k in kinds.items() if k in (FOUR, TWO, ONE)}
        if not outs:
            continue
        free = max(kinds) + 1
        twin = {}                                   # a 4 Output: the new 2 Output that takes its inputs 3/4
        for m in sorted(m for m, k in outs.items() if k == FOUR):
            twin[m] = free
            free += 1
        new_m = []
        for ln in mlines:
            f = ln.split()
            if len(f) >= 4 and int(f[0]) in twin:
                new_m.append(f"{f[0]} {TWO} {f[2]} {f[3]} ")
                new_m.append(f"{twin[int(f[0])]} {TWO} {f[2]} {int(f[3]) + 2} ")
            else:
                new_m.append(ln)
        plines = text[params[sec][1]:params[sec][2]].splitlines()
        new_p = []
        for ln in plines:
            f = ln.split()
            m = int(f[0]) if len(f) >= 4 else None
            if m not in outs:
                new_p.append(ln)
                continue
            if outs[m] == FOUR:                         # level; the two halves: 1/2 plays in run 0, 3/4 in run 1
                uses = True
                new_p.append(f"{m} {TWO} 3 {f[3]} 0 {int(which == 1)} ")
                new_p.append(f"{twin[m]} {TWO} 3 {f[3]} 0 {int(which == 0)} ")
                continue
            vals = [int(v) for v in f[3:]]
            dest, muted = vals[1], vals[2]
            if dest not in ((0, 1) if outs[m] == TWO else (0, 1, 2, 3)):
                new_p.append(ln)                        # not to the jacks (a 2 Output to the common area): as it is
                continue
            high = dest == 1 if outs[m] == TWO else dest in (2, 3)
            uses |= high
            if high and which == 1:
                vals[1] = dest - 1 if outs[m] == TWO else dest - 2
            if high != bool(which):
                vals[2] = 1
            else:
                vals[2] = muted
            new_p.append(f"{m} {outs[m]} {f[2]} " + " ".join(map(str, vals)) + " ")
        clines = text[cables[sec][1]:cables[sec][2]].splitlines()
        new_c = []
        for ln in clines:
            f = ln.split()
            if len(f) >= 7 and int(f[1]) in twin and f[3] == "0" and int(f[2]) >= 2:
                f[1], f[2] = str(twin[int(f[1])]), str(int(f[2]) - 2)
                ln = " ".join(f) + " "
            new_c.append(ln)
        edits += [(mods[sec], "\n".join(new_m) + "\n"), (params[sec], "\n".join(new_p) + "\n"),
                  (cables[sec], "\n".join(new_c) + "\n")]
        if sec < len(names) and twin:
            body = text[names[sec][1]:names[sec][2]]
            edits.append((names[sec], body + "".join(f"{n} 2Output34\n" for n in twin.values())))
    for (_, start, end), body in sorted(edits, key=lambda e: -e[0][1]):
        text = text[:start] + body + text[end:]
    return text, uses


def outputs(out):
    return {int(m.group(1)): m.group(0) for m in re.finditer(r"^  output (\d): .*$", out, re.M)}


def main():
    args = sys.argv[1:]
    env = dict(os.environ)
    if env.get("G1_MODEL") != "micro" or len(args) < 2 or not os.path.exists(args[1]):
        os.execv(REAL, [REAL] + args)
    text = open(args[1], errors="replace").read()
    low, uses = rewrite(text, 0)
    wav = args[args.index("--wav") + 1] if "--wav" in args else None
    with tempfile.TemporaryDirectory() as tmp:
        runs = []
        for which, body in [(0, low)] + ([(1, rewrite(text, 1)[0])] if uses else []):
            pch = os.path.join(tmp, f"p{which}.pch")
            open(pch, "w").write(body)
            a = list(args)
            a[1] = pch
            if wav:
                a[a.index("--wav") + 1] = os.path.join(tmp, f"w{which}.wav")
            e = dict(env)
            if which:
                for k in SECOND_RUN_DROPS:
                    e.pop(k, None)
            r = subprocess.run([REAL] + a, env=e, capture_output=True, text=True, errors="replace")
            runs.append(r)
        first = runs[0]
        out = first.stdout
        lines = outputs(out)
        hi = outputs(runs[1].stdout) if uses else {}
        for n in (3, 4):
            new = hi[n - 2].replace(f"output {n - 2}:", f"output {n}:") if n - 2 in hi else f"  output {n}: silence"
            if n in lines:
                out = out.replace(lines[n], new)
        sys.stdout.write(out)
        sys.stderr.write(first.stderr + (runs[1].stderr if uses else ""))
        if wav and os.path.exists(os.path.join(tmp, "w0.wav")):
            chans = []
            for which in range(len(runs)):
                w = wave.open(os.path.join(tmp, f"w{which}.wav"))
                n, c, sw, rate = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
                raw = w.readframes(n)
                frame = c * sw
                chans.append([[raw[i + k * sw:i + (k + 1) * sw] for i in range(0, len(raw), frame)] for k in range(c)])
            n = min(len(ch[0]) for ch in chans)
            zero = b"\0" * sw
            four = [chans[0][0], chans[0][1]] + ([chans[1][0], chans[1][1]] if uses else [[zero] * n, [zero] * n])
            ow = wave.open(wav, "wb")
            ow.setnchannels(4)
            ow.setsampwidth(sw)
            ow.setframerate(rate)
            ow.writeframes(b"".join(four[k][i] for i in range(n) for k in range(4)))
            ow.close()
        sys.exit(max(r.returncode for r in runs))


if __name__ == "__main__":
    main()
