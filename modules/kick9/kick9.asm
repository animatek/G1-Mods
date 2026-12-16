; Kick9 (G1-Mods, frame8's variant 27): a bass drum of the TR-909's kind, from Mutable
; Instruments' Plaits (synthetic_bass_drum.h, Emilie Gillet, MIT; "inadvertently 909-ish"): an
; oscillator whose pitch an envelope pulls, through a one-sided VCA, with a click and a breath
; of noise at the strike. Written again here in 24-bit fixed point; not its sustain mode.
;   inputs 0 Trig, 1 Accent, 2 Pitch       output 0 Out
;   parameters 0 Tune, 1 Decay, 2 Tone, 3 Punch, 4 Bend, 5 Dirt, 6 Accent, 7 Level
; As Kick8, the model runs at 24 kHz, a quarter of the G1's rate, a quarter of it each
; sample; the output holds each value for its four samples (what that folds over is 50 dB under
; a wave this low). The turns, in order:
;   1  the noise's generator, the attack noise (it through a low-pass), the wave: a phase from
;      -1 to 1, its triangle, a sine from that by a polynomial, and Dirt's share of the triangle
;      and of noise in the phase; the mix of the last VCA output, the click and the attack noise
;   2  the FM envelope's low-pass, the click (a slope, less its low-pass, through a resonant
;      low-pass at 5 kHz), and the phase's step: the pitch by 1 + 3.5 Punch times the FM
;      envelope, or held at a quarter turn while the FM pulse lasts (1.3 ms)
;   3  the body's and the transient's envelopes through their low-passes, the VCA
;      (3 s / (2 + |s|) + 0.3 e, s = (wave - 0.6) e: a division of 14 steps on the gain), and
;      the pulse: for 1 ms the envelopes hold and the click's slope falls; after it they decay
;      (Decay, and 5 ms for the transient) and the slope rises: the click
;   4  the tone filter and the output; Trig (looked at here: a trigger must last four samples):
;      a strike sets the three envelopes, higher with the Accent input by the Accent knob's
;      share, and both pulses; else the pitch (Tune's, moved by the Pitch input, a semitone
;      $8000), the tone filter's factor and Dirt's share from it.
; What Plaits' one-poles are a sample at 48 kHz is the same time constant a step here. Ours and
; not Plaits': the dirty wave is the triangle (Plaits': a rounder one), the attack noise is
; about 0 and has no high-pass, a plain strike is 0.6 of a full one (Plaits': 0.3).
; The click's filter, the mix and the tone filter run at 1/4 of the model's levels.
; X data (63 words):
; [0] whose turn it was, [1] 1, [2] 0.4 of the Accent knob, [3] 0.6: a plain strike,
; [4] the click's fall, 0.19 a step, [5] 0.19: the envelopes' low-pass,
; [6] the FM envelope's low-pass, [7] 0.078: the click's high-pass, [8] its state,
; [9] the click's low-pass's states:, [10] its (r + g) / 2, [11] the other state, [12] its h,
; [13] its g, [14] the click / 4, [15] the FM pulse's steps left,
; [16] the FM envelope's decay a step (Bend), [17] the FM envelope, [18] Punch * 3.5 / 4,
; [19] the pitch F0', [20] the tone filter's factor, [21] its state, [22] Level, [23] the output,
; [24] Trig's last value, [25] 1/6, [26] $00ffff, [27] the cubic's, [28] four,
; [29] coefficients,, [30] 2^f / 2, [31] F0 (Tune), [32] 0.28: 840 Hz,
; [33] 2^(9 tone) / 512 (Tone), [34] Dirt, [35] $0343fd: the noise's multiplier,
; [36] the noise's state, [37] 0.35: the attack noise's level, [38] 0.0975: its low-pass,
; [39] the attack noise, [40] 0.004: the phase noise's low-pass, [41] the phase noise,
; [42] Dirt, less at a high pitch, [43] the phase, -1 to 1, [44] the sine's three,
; [45] coefficients, [46] / 2, [47] the wave, [48] Tone, [49] the mix / 4, [50] 0.19 again,
; [51] the body envelope's low-pass, [52] the transient envelope's, [53] 0.3, [54] 0.075,
; [55] the VCA's output / 4, [56] the pulse's steps left,
; [57] the body envelope's decay a step (Decay), [58] the body envelope,
; [59] 1/120: the transient envelope's decay, [60] the transient envelope,
; [61] the click's rise, 0.75 a step, [62] the click's slope.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 123 -> 113 cycles on the chip's dearest way (103 ->
; 99 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:(r3),x0            ;       whose turn it was
    tfr x0,a
    add #<$1,a
    and #<$3,a
    cmp #<$1,a
    move a1,x:(r3)
    blt ph3                 ;       the dearest turn by the shortest way
    beq ph4
    cmp #<$2,a
    beq ph1
; === 2: the FM envelope's low-pass, the click's filter, the phase's step
    lua (r3+$5),r2
    move x:(r3+$11),x0
    tfr x0,b
    move x:(r2)+,y1
    move x:(r2),a
    sub a,b
    move x:(r3+$3e),x0
    move b,x1
    mac y1,x1,a
; --- the click: the slope less its low-pass, through a low-pass at 5 kHz, q 2
    tfr x0,b
    move a,x:(r2)+ a,y0     ;       y0 = the FM envelope, low-passed
    move x:(r2)+,y1
    move x:(r2),a
    sub a,b
    move b,x1
    mac y1,x1,a
    mac -y1,x1,b a,x:(r2)+  ;       the slope less the low-pass's new value
    asr #$2,b,b
    move x:(r2)+,x0
    move x:(r2)+,y1
    mac -x0,y1,b x:(r2)+,a
    mac -x0,y1,b            ;       - (r + g) s1
    sub a,b x:(r2)+,y1        ;       - s2
    move x0,x1              ;       x1 = s1
    move b,x0
    mpy x0,y1,b x:(r2)+,y1    ;       hp
    move b,x0
    mpy x0,y1,b a,x0        ;       g hp; x0 = s2
    tfr x1,a
    add b,a                 ;       a = bp
    add a,b
    tfr x0,a a,x1
    move b,x:(r3+$9)
    mpy y1,x1,b             ;       g bp
    add b,a                 ;       lp
    add b,a a,x:(r2)+
    move a,x:(r3+$b)
; --- the phase: held at a quarter turn while the FM pulse lasts, else a step of the pitch by
;     1 + 3.5 Punch times the FM envelope, which decays
    move x:(r2)+,a
    tst a
    bne fpulse
    move x:(r2)+,y1
    move x:(r2),x0
    tfr x0,a
    mac -x0,y1,a
    move x:(r3+$2b),b
    move a,x:(r2)+
    move x:(r2)+,x0
    mpy y0,x0,a
    asr a #$10,x0           ;       1/8
    add x0,a
    move x:(r2)+,y1
    move a,x0
    mpy x0,y1,a
    asl a                   ;       F (1 + m) / 4: of a phase from -1 to 1
    add b,a
    move a1,x:(r3+$2b)             ;       and it wraps
    bra join
fpulse:
    sub #<$1,a
    move #$c0,x0            ;       -1/2
    move a1,x:(r3+$f)
    move x0,x:(r3+$2b)
    bra join
; === 4: the tone filter, the output; a strike, or the pitch
ph4:
    lua (r3+$14),r2
    move x:(r3+$31),a
    move x:(r2)+,y1
    move x:(r2),b
    sub b,a
    move a,x0
    mac x0,y1,b
    move x:$0,y1            ; @in0  y1 = Trig
    move b,x:(r2)+ b,y0
    move x:(r2)+,x0
    mpy y0,x0,a
    move a,x:(r2)+
    move x:(r2),a          ;       a = its last value
    tst a y1,x:(r2)+
    bgt nohit               ;       Trig was high already
    tfr y1,a
    tst a
    ble nohit               ;       Trig is low
; --- the strike: the envelopes at 0.6 + 0.4 accent, the FM envelope at 1, both pulses
    move x:$0,x0            ; @in1  Accent, as it is now
    tfr x0,b
    tst b
    clr b iflt
    asl #$2,b,b             ;       a full control level (1/4) is 1
    move x:(r3+$1),x0
    cmp x0,b
    tgt x0,b                ;       at most 1
    move x0,x:(r3+$11)
    move b,x0
    move x:(r3+$2),y0             ;       the knob: what an accented strike adds
    mpy y0,x0,b
    move x:(r3+$3),y0           ;       the plain strike
    add y0,b
    clr a
    add #<$18,a             ;       24 steps: 1 ms of pulse
    move b,x:(r3+$3c)
    move a1,x:(r3+$38)
    add #<$7,a              ;       31 steps: 1.3 ms of FM pulse
    move b,x:(r3+$3a)
    move a1,x:(r3+$f)
    bra join
; --- the pitch: F0' = F0 * 2^(octaves): the octaves * 2^16 in a word, whole ones above the fraction
nohit:
    move x:$0,x0            ; @in2  Pitch
    move x:(r2)+,y0          ;       1/6: a semitone is 2^-8, an octave 12 of them, / 128
    mpy y0,x0,a #$fb,x0
    cmp x0,a
    tlt x0,a                ;       at least -5
    move #$6,x0
    cmp x0,a
    tgt x0,a                ;       at most 6
    move a1,x1
    tfr x1,b x:(r2)+,y0
    asr #$10,b,b            ;       b1 = the whole octaves
    and y0,a
    asl #$7,a,a
    move x:(r2)+,y1
    move a1,x0              ;       x0 = the fraction of an octave
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a x:(r2)+,x0       ;       2^fraction / 2
    add #<$5,b
    move a,y1
    mpy x0,y1,a x:(r2)+,x0
    asr #$4,a,a
    asl b1,a,a              ;       times 2^(octaves + 1)
    cmp x0,a
    tgt x0,a                ;       at most 840 Hz
    move x:(r2)+,y1
    move a,x0
; --- the tone filter's factor, 4 f0 2^(9 tone), at most 1; Dirt, less by half the pitch
    move x0,x:(r3+$13)
    mpy x0,y1,b
    asl #$8,b,b
    asr a
    move b,x:(r3+$14)
    move x:(r3+$1),b
    sub a,b
    move x:(r2)+,y1
    move b,x0
    mpy x0,y1,a
    move a,x:(r3+$2a)
    bra join
; === 1: the noise, the wave, the mix
ph1:
    lua (r3+$23),r2
    move x:(r2)+,y0         ;       x = x * $0343fd
    move x:(r2),x0
    mpy y0,x0,a
    asr a
    move a0,x:(r2)+
    move a0,x0              ;       x0 = the noise, -1 to 1
    move x:(r2)+,y1
    mpy x0,y1,a x:(r2)+,y1
    move x:(r2),b
    sub b,a
    move a,x1
    mac y1,x1,b
    tfr x0,a
    move b,x:(r2)+            ;       the attack noise
    move x:(r2)+,y1
    asr a x:(r2),b
    sub b,a
    move a,x1
    mac y1,x1,b
    move b,x:(r2)+ b,y1       ;       y1 = the phase noise
    move x:(r2)+,x0
    mpy x0,y1,a
    asl a x:(r2)+,b
    add b,a
    move a1,x1
    tfr x1,a                ;       the phase and Dirt's noise, wrapped
    abs a #$40,b
    sub a,b
    asl b                   ;       the triangle: 1 - 2 |phase|
    move b,x0
    mpy x0,x0,a x:(r2)+,y1    ;       the sine: t (a + b t^2 + c t^4)
    tfr x0,b
    move a,y0
    mpy y1,y0,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy y1,y0,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a
    asl a
    sub a,b
    move x:(r3+$2a),y0
    move b,x1
    mac x1,y0,a             ;       and Dirt's share of the triangle in its place
    move x:(r3+$27),b
; --- the mix: - the VCA's output - (the click + the attack noise) by the transient envelope and Tone
    move a,x:(r2)+
    move x:(r3+$e),a
    asr #$2,b,b
    add b,a
    move x:(r3+$34),y0
    move a,x0
    mpy y0,x0,a
    move x:(r2)+,y0
    move a,x0
    mpy y0,x0,a
    move x:(r3+$37),b
    add b,a
    neg a
    move a,x:(r2)+
    bra join
bpulse:
    sub #<$1,a
    move x:(r3+$3e),x0
    move a1,x:(r3+$38)
    move x:(r3+$4),y1
    tfr x0,a
    mac -x0,y1,a
    move a,x:(r3+$3e)
    bra join
; === 3: the envelopes' low-passes, the VCA, the pulse
ph3:
    lua (r3+$32),r2
    move x:(r3+$3a),x0
    tfr x0,b
    move x:(r2)+,y1
    move x:(r2),a
    sub a,b
    move x:(r3+$3c),x0
    move b,x1
    mac y1,x1,a
    tfr x0,b a,x:(r2)+ a,y0 ;       y0 = the body's envelope, low-passed
    move x:(r2),a
    sub a,b
    move b,x1
    mac y1,x1,a
    move a,x:(r2)+
; --- the VCA: s = (wave - 0.6) e; 3 s / (2 + |s|) + 0.3 e. With S = s / 2 the gain 3 / (2 + |s|)
;     is 4 Q, Q = 0.375 / (0.5 + |S| / 2), and the output / 4 is S Q + 0.075 e
    move x:(r3+$2f),a
    asr a x:(r2)+,x0
    sub x0,a
    move a,x0
    mpy y0,x0,a
    abs a a,x1              ;       x1 = S
    asr a #$40,x0           ;       1/2
    add x0,a                ;       (and the carry is clear for the division)
    move a,x0
    move #$30,a             ;       0.375
    rep #<$e
    div x0,a
    move a0,x0              ;       Q * 2^13
    mpy x1,x0,a x:(r2)+,x0
    asl #$a,a,a
    mac y0,x0,a
    move a,x:(r2)+
; --- the pulse (1 ms): the envelopes hold and the click's slope falls; after it they decay and
;     the slope rises
    move x:(r2)+,a
    tst a
    bne bpulse
    move x:(r2)+,y1
    move x:(r2),x0
    tfr x0,a
    mac -x0,y1,a
    move a,x:(r2)+
    move x:(r2)+,y1
    move x:(r2),x0
    tfr x0,a
    mac -x0,y1,a
    move a,x:(r2)+
    move x:(r2)+,y1
    move x:(r2),x0
    move x:(r3+$1),a
    sub x0,a
    tfr x0,b a,x1
    mac y1,x1,b
    move b,x:(r2)+
join:
; --- every sample: the output as the model left it
    move x:(r3+$17),b
    lua (r3+$3f),r3
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
