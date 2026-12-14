#!/usr/bin/env python3
"""Renders the two hi-hats this repository's Hat9 bank is made of: Hat8's recipe (modules/hat8, after
Plaits' 808 hi-hat, Emilie Gillet, MIT) in floating point at 96 kHz, where Hat8 runs at 24 kHz in
fixed point. Six square oscillators at Plaits' ratios, a resonant band-pass over their sum, Hat8's
swing VCA (4 times what is over 0, a tenth of what is under, x / (1 + |x|), plus 0.1, by the
envelope) and a high-pass at the band-pass's frequency; a strike of 0.6 as Hat8's. The closed hat
falls as Hat8's Decay, the open one as its longest decay (Hat8 with its Open input held).

    modules/hat9/own_hats.py closed.wav open.wav [--tune 104] [--tone 112] [--decay 50]
    modules/hat9/make_bank.py modules/hat9/bank.json --closed closed.wav --open open.wav --source "..."

Tune, Tone and Decay are Hat8's knobs (0 to 127, its laws). Writes 24-bit mono WAVs.
"""
import argparse
import math
import wave

FS = 96000
RATIOS = (1.0, 1.304, 1.466, 1.787, 1.932, 2.536)     # Hat8's (Plaits')


def svf(cutoff, q):
    """A state variable filter's step (Plaits' FREQUENCY_ACCURATE): (band-pass, high-pass) of each input."""
    g = math.tan(math.pi * cutoff / FS)
    r = 1 / q
    h = 1 / (1 + r * g + g * g)
    s = [0.0, 0.0]

    def step(x):
        hp = (x - r * s[0] - g * s[0] - s[1]) * h
        bp = g * hp + s[0]
        s[0] = g * hp + bp
        lp = g * bp + s[1]
        s[1] = g * bp + lp
        return bp, hp
    return step


def render(seconds, tune, tone, decay, opened):
    f0 = 20.6017 * 2 ** (tune / 24)                       # Hat8's Tune
    cutoff = min(150 * 2 ** (tone / 127 * 6), 10800)       # Hat8's Tone
    bp = svf(cutoff, 3 + 3 * tone / 127)
    hp = svf(cutoff, 0.5)
    per_step = 0.006 * 2 ** (-7 * (127 if opened else decay) / 127)    # Hat8's decay a step of 24 kHz
    fall = (1 - per_step) ** 0.25
    env = 2 * 0.6 * (1 - decay / 128 / 4)
    phases = [0.0] * 6
    out = []
    for _ in range(int(seconds * FS)):
        high = 0
        for i, r in enumerate(RATIOS):
            phases[i] = (phases[i] + f0 * r / FS) % 1.0
            high += phases[i] < 0.5
        v = bp(0.33 * high - 1.0)[0]
        x = 4 * v if v > 0 else 0.1 * v
        y = (x / (1 + abs(x)) + 0.1) * env
        out.append(hp(y)[1])
        env *= fall
    return out


def write(path, x):
    top = max(abs(v) for v in x) or 1.0
    w = wave.open(path, "w")
    w.setnchannels(1), w.setsampwidth(3), w.setframerate(FS)
    w.writeframes(b"".join(round(v / top * 0.9 * (2 ** 23 - 1)).to_bytes(3, "little", signed=True) for v in x))
    w.close()


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("closed"), p.add_argument("open")
    p.add_argument("--tune", type=int, default=104), p.add_argument("--tone", type=int, default=112)
    p.add_argument("--decay", type=int, default=50)
    a = p.parse_args()
    write(a.closed, render(0.4, a.tune, a.tone, a.decay, False))
    write(a.open, render(1.0, a.tune, a.tone, a.decay, True))


if __name__ == "__main__":
    main()
