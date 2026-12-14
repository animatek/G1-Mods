#!/usr/bin/env python3
"""Makes Hat9's bank (bank.json) from two recordings: a closed and an open hi-hat.

    modules/hat9/make_bank.py out.json --closed closed.wav --open open.wav
    modules/hat9/make_bank.py out.json --raw rom.bin 32000 --closed-at 24576:6144 --open-at 0:24576

A recording is thinned to its bank rate (16 kHz) by dropping samples (nothing filtered: what folds
over is kept, and the player's short pulses give it back; measured against a low-pass on the TR-909's
closed hat, 2.0 dB from the source's spectrum where 2.7), made flat by its own level (measured over 256 samples at a
time), and cut to --bits bits a sample (3 by default; 2, 3 or 4): 24 / bits samples a word, the
first in the word's top, a sample's code c (two's complement) standing for (c + 0.5) / 2^(bits - 1)
of the level. The levels, one a block of 256 samples, are kept as fractions of the largest, with a
silence after the last.
The open hi-hat is long, and its tone hardly changes after its first tenth of a second: only its
first --open-keep seconds are kept, and the last --open-loop seconds of those (made seamless by a
crossfade) play again and again while its levels go on to the recording's end (--open-keep 0
keeps it all, as before). The closed one is kept whole.
--raw reads unsigned bytes (a sample ROM's) at the rate given. Nothing of a recording goes into
the repository but what is made from this repository's own modules: a bank of anything else is
its owner's, and is given to the build by G1MODS_HAT9_BANK=path.
A bank made before 2026-12-14 (two bits, no "bits" key, no loop) still builds and plays as it did;
the same command again makes it in the new coding.
"""
import argparse
import json
import math
import wave

STEPS = {2: 0.996, 3: 0.586, 4: 0.335}    # a quantiser's best step for a signal of level 1, by bits
BLOCK = 256                               # samples a level
WORDS = 1300                              # at most, samples and levels: Y memory a DSP has about 1,440 of


def read_wav(path):
    w = wave.open(path)
    n, ch, width, rate = w.getnframes(), w.getnchannels(), w.getsampwidth(), w.getframerate()
    raw = w.readframes(n)
    x = [int.from_bytes(raw[i:i + width], "little", signed=width > 1) - (128 if width == 1 else 0)
         for i in range(0, len(raw), width * ch)]
    top = max(1, max(abs(v) for v in x))
    start = next(i for i, v in enumerate(x) if abs(v) > 0.02 * top)        # from the strike
    return [v / top for v in x[start:]], rate


def segment(x, rate_in, rate, bits=3, floor_db=-36.0, longest=0.77, keep=0.0, loop=0.0):
    """{'rate', 'words', 'levels', 'play', 'loop'} of a recording x (floats) at rate_in, kept until it has fallen to
    floor_db, and no longer than `longest` seconds: one that still sounds then is faded out over its last quarter.
    keep > 0: only its first `keep` seconds of samples, the last `loop` seconds of them played again and again to
    its end. 'play' is the words played in all, 'loop' the words at the end of 'words' that repeat."""
    per = 24 // bits
    step = STEPS[bits]
    x = [x[int(i * rate_in / rate)] for i in range(int(min(len(x) / rate_in, longest) * rate))]
    if len(x) >= int(longest * rate):
        n = len(x) // 4
        x[-n:] = [v * (n - i) / n for i, v in enumerate(x[-n:])]
    blocks = [math.sqrt(sum(v * v for v in x[i:i + BLOCK]) / len(x[i:i + BLOCK])) for i in range(0, len(x), BLOCK)]
    top = max(blocks)
    last = max(i for i, v in enumerate(blocks) if v > top * 10 ** (floor_db / 20))
    blocks = blocks[:last + 1]
    x = x[:len(blocks) * BLOCK]
    flat = [v / max(blocks[min(i // BLOCK, len(blocks) - 1)], 1e-9) for i, v in enumerate(x)]
    flat += [0.0] * (-len(flat) % per)
    play = len(flat) // per
    loop_words = 0
    if keep > 0 and loop > 0 and keep * rate < len(flat):
        stored = int(keep * rate) // per * per
        span = int(loop * rate) // per * per
        assert 0 < span < stored, "--open-loop is to be shorter than --open-keep"
        fade = min(span // 2, 512)
        flat = flat[:stored]
        for i in range(stored - fade, stored):        # an equal-power crossfade into what comes before the loop's start
            w = (i - (stored - fade) + 1) / fade
            flat[i] = flat[i] * math.sqrt(1 - w) + flat[i - span] * math.sqrt(w)
        loop_words = span // per
    words = []
    for i in range(0, len(flat), per):
        word = 0
        for v in flat[i:i + per]:
            code = max(-(1 << bits - 1), min((1 << bits - 1) - 1, math.floor(v / step)))
            word = word << bits | code & ((1 << bits) - 1)
        words.append(word)
    return dict(rate=rate, words=words, levels=blocks, play=play, loop=loop_words)


def make(closed, opened, closed_rate=16000, open_rate=16000, source="", bits=3, keep=0.4, loop=0.2):
    """closed, opened: (samples, rate). The bank as bank.json holds it."""
    c = segment(closed[0], closed[1], closed_rate, bits)
    o = segment(opened[0], opened[1], open_rate, bits, keep=keep, loop=loop)
    top = max(c["levels"] + o["levels"])
    for s in (c, o):
        s["levels"] = [min(0x7FFFFF, round(v / top * 2 ** 23)) for v in s["levels"]] + [0]
    size = sum(len(s["words"]) + len(s["levels"]) for s in (c, o))
    assert size <= WORDS, f"{size} words of samples and levels, at most {WORDS}: fewer bits, a lower rate or a shorter --open-keep"
    return dict(source=source, bits=bits, closed=c, open=o)


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("out")
    p.add_argument("--closed"), p.add_argument("--open")
    p.add_argument("--raw", nargs=2, metavar=("FILE", "RATE"))
    p.add_argument("--closed-at"), p.add_argument("--open-at")
    p.add_argument("--closed-rate", type=int, default=16000), p.add_argument("--open-rate", type=int, default=16000)
    p.add_argument("--bits", type=int, default=3, choices=sorted(STEPS))
    p.add_argument("--open-keep", type=float, default=0.4, help="seconds of the open hi-hat kept (0: all of it)")
    p.add_argument("--open-loop", type=float, default=0.2, help="the last seconds of those, played again to its end")
    p.add_argument("--source", default="")
    a = p.parse_args()
    if a.raw:
        data, rate = open(a.raw[0], "rb").read(), int(a.raw[1])
        cut = lambda at: [(b - 128) / 128 for b in data[int(at.split(":")[0]):int(at.split(":")[0]) + int(at.split(":")[1])]]
        closed, opened = (cut(a.closed_at), rate), (cut(a.open_at), rate)
    else:
        closed, opened = read_wav(a.closed), read_wav(a.open)
    bank = make(closed, opened, a.closed_rate, a.open_rate, a.source, a.bits, a.open_keep, a.open_loop)
    json.dump(bank, open(a.out, "w"))
    size = 0
    for name in ("closed", "open"):
        s = bank[name]
        per = 24 // bank["bits"]
        size += len(s["words"]) + len(s["levels"])
        print(f"{name}: {len(s['words'])} words of samples ({len(s['words']) * per / s['rate']:.2f} s at {s['rate']} Hz, "
              f"{bank['bits']} bits), played {s['play'] * per / s['rate']:.2f} s"
              + (f" (its last {s['loop'] * per / s['rate']:.2f} s again and again)" if s["loop"] else "") + f", {len(s['levels'])} levels")
    print(f"{size} words of Y memory")


if __name__ == "__main__":
    main()
