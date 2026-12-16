; Kick8 (G1-Mods, frame8's variant 24): a bass drum after the TR-808's circuit, from the
; "808 bass drum model, revisited" of Mutable Instruments' Plaits (analog_bass_drum.h, Emilie
; Gillet, MIT): written again here in 24-bit fixed point. Not its sustain mode.
;   inputs 0 Trig, 1 Accent, 2 Pitch       output 0 Out
;   parameters 0 Tune, 1 Decay, 2 Tone, 3 Punch, 4 Bend, 5 Accent, 6 Level
; The model runs at 24 kHz, a quarter of the G1's rate, and a quarter of it each sample: what a
; module costs is its dearest sample, so the model's step is cut in four parts that take turns,
; and the output holds each value for its four samples (what that folds over is 50 dB under a
; wave this low). A bass drum has nothing up where a quarter of the rate cuts it; the click of
; its strike is a little duller. The turns, in order:
;   T  the pulse (1 ms, its height the strike's) and its edges through a diode
;   F  the FM pulse (6 ms, Punch), the retrigger pulse at its end, and Bend: the drum's own
;      low-pass output through a diode, pulling the pitch (the 808's droop)
;   R  the resonator, a state variable filter the pulse strikes: its band-pass output is the
;      drum, its damping Decay's
;   P  Tone (a one-pole low-pass over the drum and the pulse's leak), the output's next value,
;      and either a strike or the pitch: a rising edge at Trig (looked at here, so a trigger
;      must last four samples) starts both pulses, the height a plain strike's and, on top,
;      the Accent knob's share of the rest times the Accent input (an accent only adds);
;      without one, the pitch: Tune's, moved by the Pitch input as a note is (a semitone is
;      $8000), five octaves down to six up: 2^octaves is a cubic for the fraction and a shift.
; Everything that is linear runs at 1/16 of the model's levels (its pulse is up to 10). F is the
; frequency in Hz / 3000 (the model's f * 8 at 24 kHz), g = pi F / 8, and the damping
; r = 1 / (1 + q f) is a division of 20 steps; the diode's two are of 12 (11 bits of a curve
; that only shapes the strike). The model scales its input by 0.001 / f0, so that g * input
; does not depend on the pitch: here that product is made directly, pi / 500 * (1 + m) * the
; pulse, m the FM, and 1.2 times that, which is what the model loses in level at 24 kHz.
; A turn reads its words through r2, in the order they lie in, most of them beside an
; instruction that computes (no cycle of their own); a word of another turn costs two.
; X data (52 words):
; [0] whose turn it was, [1] the pulse's steps left, [2] the pulse,
; [3] 1/2.4: the pulse's low-pass (0.1 ms), [4] the pulse's low-pass, [5] 0.044,
; [6] the FM pulse's steps left, [7] 1/2.4 again, [8] the FM pulse's low-pass,
; [9] 1.7 / 4 * 128/127, [10] Punch, [11] 0.7 / 16, [12] 16 * 0.08 / 4, [13] Bend,
; [14] 2^(9 tone) / 512 (Tone), [15] the pulse's leak (Tone), [16] the tone filter's state,
; [17] Level, [18] the output, [19] Trig's last value, [20] 1/6, [21] -5 octaves, [22] 6 octaves,
; [23] $00ffff, [24] the cubic's, [25] four, [26] coefficients,, [27] 2^f / 2, [28] F0 (Tune),
; [29] 0.28: 840 Hz, [30] m / 4, the pitch's pull, [31] the pitch F0', [32] pi / 4,
; [33] q / 2^18 (Decay), [34] 2^-12, [35] the resonator's first state, [36] its second,
; [37] the pulse after the diode, [38] 0.2, [39] the retrigger pulse, [40] 32 * 1.2 pi / 500,
; [41] the band-pass output, [42] the low-pass output, [43] the pulse's height,
; [44] 1/4.8: the pulse's decay (0.2 ms), [45] 0.7, [46] -0.8 / 16, [47] 1/1200: 50 ms,
; [48] 144: 6 ms, [49] 1, [50] what an accent adds to the height (Accent),
; [51] a plain strike's height, 5.1 / 16.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 131 -> 121 cycles on the chip's dearest way (110 ->
; 105 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:(r3),x0            ;       whose turn it was
    tfr x0,a
    add #<$1,a
    and #<$3,a
    cmp #<$1,a
    move a1,x:(r3)
    blt phf
    beq phr
    cmp #<$2,a
    beq php
; === T: the pulse and its diode
; --- Q39/Q40: the pulse at its height, its last step 1 lower, then its decay (0.2 ms)
    lua (r3+$1),r2
    move x:(r2)+,a
    tst a
    beq pdecay
    sub #<$1,a
    move x:(r3+$2b),b             ;       the height / 16
    move a1,x:(r3+$1)
    tst a #$8,x0            ;       1/16
    sub x0,b ifeq
pdone:
    move b,x:(r2)+ b,y1    ;       y1 = the pulse
; --- C40/R163/R162/D83: the pulse less its low-pass (0.1 ms), a little of itself, a diode
    move x:(r2)+,y0
    move x:(r2),a
    sub a,b
    move b,x0
    mac y0,x0,a
    move a,x:(r2)+ a,y0
    tfr y1,a x:(r2)+,x0
    sub y0,a
    mac x0,y1,a             ;       v = (pulse - low-pass) + 0.044 pulse
    tst a
    bge dpos
    abs a                   ;       below 0 the diode: 0.7 * 2 v / (1 + 2 |v|) in the model's units; here
    move a,x0               ;       -0.0875 Q, Q = (|v| / 2) / (1/32 + |v|), a division of 12 steps
    tfr x0,b
    asr b #$4,y0            ;       b = |v| / 2; 1/32
    add y0,a                ;       (and the carry is clear for the division)
    move a,y0
    rep #<$c
    div y0,b
    move x:(r3+$2d),y0
    move b0,x0              ;       Q * 2^11, an integer
    mpy -y0,x0,a
    asl #$9,a,a
dpos:
    move a,x:(r3+$25)         ;       the pulse after the diode
    bra join
pdecay:
    move x:(r3+$2),x0
    move x:(r3+$2c),y0
    tfr x0,b
    mac -y0,x0,b
    bra pdone
; === F: the FM pulse, the retrigger pulse, and the pitch's two pulls
; --- Q41/Q42: the FM pulse (6 ms, 127/128); the retrigger pulse starts at its end, -0.8, and
;     decays (50 ms)
phf:
    lua (r3+$6),r2
    move x:(r2)+,a
    tst a
    beq fdecay
    sub #<$1,a
    clr b #$7f,y0           ;       y0 = the FM pulse
    move a1,x:(r3+$6)
    move x:(r3+$2e),x0
    tst a
    teq x0,b                ;       its last step: the retrigger pulse
fdone:
    move x:(r2)+,x1
    move b,x:(r3+$27)
    tfr y0,b x:(r2),a       ;       the FM pulse's low-pass (0.1 ms)
    sub a,b
    move b,x0
    mac x1,x0,a
    move a,x:(r2)+ a,y1
    move x:(r2)+,x0
    mpy x0,y1,a x:(r2)+,x1
    move x:(r3+$2a),x0
    move a,y1
    mpy y1,x1,a             ;       times Punch
; --- Q43 and R170's leak: punch = 0.7 + diode(10 lp - 1), from the last step's low-pass
    move #$50,y1            ;       10/16
    mpy x0,y1,a a,x1        ;       x1 = the attack's FM / 4
    asl #$4,a,a             ;       10 lp / 16
    move #$8,x0
    sub x0,a                ;       (10 lp - 1) / 16
    bge qpos
    abs a                   ;       below 0 the diode: 0.7 * 2 v / (1 + 2 |v|) in the model's units; here
    move a,x0               ;       -0.0875 Q, Q = (|v| / 2) / (1/32 + |v|), a division of 12 steps
    tfr x0,b #$4,y0         ;       1/32
    asr b                   ;       b = |v| / 2
    add y0,a                ;       (and the carry is clear for the division)
    move a,y0
    rep #<$c
    div y0,b
    move x:(r3+$2d),y0
    move b0,x0              ;       Q * 2^11, an integer
    mpy -y0,x0,a
    asl #$9,a,a
qpos:
    move x:(r2)+,x0
    add x0,a x:(r2)+,y0    ;       punch / 16
    move a,x0
    mpy y0,x0,a x:(r2)+,y1
    move a,x0
    mpy x0,y1,a             ;       times Bend: the drum's own FM / 4
    add x1,a
    move a,x:(r3+$1e)             ;       m / 4
    bra join
fdecay:
    move x:(r3+$27),x0
    move x:(r3+$2f),y1
    tfr x0,b #$0,y0         ;       y0 = no FM pulse
    mac -x0,y1,b
    bra fdone
; === P: Tone and the output's next value, then a strike or the pitch
; --- Tone: a one-pole low-pass at 4 f0 2^(9 tone), over the drum and the pulse's leak
php:
    lua (r3+$e),r2
    move x:(r3+$1f),x0
    move x:(r2)+,y1
    mpy x0,y1,a x:(r2)+,y0
    asl #$8,a,a
    move x:(r3+$25),x0
    mpy y0,x0,b x:(r2),a a,y1 ;       its factor, at most 1; the pulse's leak
    move x:(r3+$29),x0
    add x0,b                ;       and bp
    sub a,b
    move b,x0
    mac x0,y1,a
    move a,x:(r2)+
; --- the output: the model's level / 4, by Level, held for the model's step
    asl #$2,a,a
    move x:(r2)+,x0 a,y1
    mpy x0,y1,a
    move x:$0,y1            ; @in0  y1 = Trig
; --- a rising edge at Trig: both pulses start, the strike's height from the Accent input
    move a,x:(r2)+
    move x:(r2),a          ;       a = its last value
    tst a y1,x:(r2)+
    bgt nohit               ;       Trig was high already
    tfr y1,a
    tst a
    ble nohit               ;       Trig is low
    clr a
    add #<$18,a             ;       24 steps: 1 ms of pulse
    move x:(r3+$30),x0           ;       6 ms of FM pulse
    move a1,x:(r3+$1)
    move x0,x:(r3+$6)
    move x:$0,x0            ; @in1  Accent, as it is now
    tfr x0,b
    tst b
    clr b iflt
    asl #$2,b,b             ;       a full control level (1/4) is 1
    move x:(r3+$31),x0
    cmp x0,b
    tgt x0,b                ;       at most 1
    move x:(r3+$32),y0             ;       the knob: what an accented strike adds
    move b,x0
    mpy y0,x0,b
    move x:(r3+$33),y0           ;       the plain strike's height
    add y0,b
    move b,x:(r3+$2b)
    bra join
; --- Pitch: F0' = F0 * 2^(octaves): the octaves * 2^16 in a word, whole ones above the fraction
nohit:
    move x:$0,x0            ; @in2  Pitch
    move x:(r2)+,y0          ;       1/6: a semitone is 2^-8, an octave 12 of them, / 128
    mpy y0,x0,a x:(r2)+,x0
    cmp x0,a
    tlt x0,a                ;       at least -5
    move x:(r2)+,x0
    cmp x0,a
    tgt x0,a                ;       below 6
    move a1,x1
    tfr x1,b x:(r2)+,y0
    asr #$10,b,b            ;       b1 = the whole octaves
    and y0,a
    asl #$7,a,a
    move x:(r2)+,y1
    move a1,x0              ;       x0 = the fraction of an octave
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    add #<$5,b
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a x:(r2)+,x0       ;       2^fraction / 2
    move a,y1
    mpy x0,y1,a x:(r2)+,x0
    asr #$4,a,a
    asl b1,a,a              ;       times 2^(octaves + 1)
    cmp x0,a
    tgt x0,a                ;       at most 840 Hz
    move a,x:(r3+$1f)
    bra join
; === R: the resonator
; --- Q43/R165: F = F0' (1 + m); g = pi F / 8, r = 1 / (1 + q f), 1 - h = e - e^2, e = r g + g^2
phr:
    lua (r3+$1e),r2
    move x:(r2)+,x0
    move x:(r2)+,y1
    mpy x0,y1,a x:(r2)+,x1
    asl #$2,a,a
    add y1,a x:(r2)+,x0
    move a,y1               ;       y1 = F
    mpy y1,x1,a
    asr a
    mpy x0,y1,a x:(r2)+,x0 a,y0 ;       y0 = g
    asl #$2,a,a
    add x0,a                ;       (1 + q f) / 4096 (and the carry is clear for the division)
    tfr x0,a a,x1
    rep #<$14
    div x1,a
    move a0,x1              ;       x1 = r * 2^-4
    mpy x1,y0,a
    asl #$4,a,a
    mac y0,y0,a
    move a,x0               ;       e
    mac -x0,x0,a
; --- the filter: hp = (in - (r + g) s1 - s2) h, bp = s1 + g hp, s1 = bp + g hp,
;     lp = s2 + g bp, s2 = lp + g bp. g hp is made of two parts: the states', and the input's,
;     g in h = 1.2 pi / 500 (1 + m) (the pulse - 0.2 retrigger) h
    move x:(r2)+,x0
    mpy -x1,x0,a a,y1       ;       y1 = 1 - h
    asl #$4,a,a             ;       - r s1
    mac -y0,x0,a x:(r2)+,b    ;       - g s1
    sub b,a                 ;       - s2
    move x:(r2)+,b
    move a,x0
    mac -x0,y1,a            ;       times h
    move a,x0
    mpy y0,x0,a x:(r2)+,x0  ;       the states' part of g hp
    move x:(r2)+,x1
    mac -x1,x0,b x:(r2)+,x0   ;       the pulse - 0.2 retrigger
    move b,x1
    mpy x1,x0,b
    move x:(r3+$1e),x1
    move b,x0
    mpy x1,x0,b
    asl #$2,b,b
    add x0,b                ;       times 1 + m
    move b,x0
    mac -x0,y1,b            ;       times h
    asr #$5,b,b
    add b,a                 ;       g hp
    move x:(r3+$23),b
    add a,b                 ;       b = bp
    add b,a
    move b,x:(r2)+ b,y1      ;       bp, kept for Tone
    move a,x:(r3+$23)
    mpy y1,y0,a             ;       g bp
    move x:(r3+$24),b
    add a,b                 ;       lp
    add a,b b,x:(r2)+       ;       s2 = lp + g bp
    move b,x:(r3+$24)
join:
; --- every sample: the output as the model left it
    move x:(r3+$12),b
    lua (r3+$34),r3   ;       r3 -> past the data
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
