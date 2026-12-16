; Snare9 (G1-Mods, frame8's variant 28): a snare drum of the TR-909's kind, from Mutable
; Instruments' Plaits (synthetic_snare_drum.h, Emilie Gillet, MIT): two oscillators at 1 : 1.47
; that an envelope lifts at the strike and that pull at each other as the 909's do, and noise
; through a low-pass and a high-pass with an envelope that holds before it falls. Written again
; here in 24-bit fixed point; not its sustain mode.
;   inputs 0 Trig, 1 Accent, 2 Pitch       output 0 Out
;   parameters 0 Tune, 1 Decay, 2 Snappy, 3 Punch, 4 Accent, 5 Level
; As Kick8, the model runs at 24 kHz, a quarter of the G1's rate, a quarter of it each
; sample; the output holds each value for its four samples. The turns, in order:
;   1  the drum's envelope (half as fast under 1/32) and the FM envelope; the oscillators' step,
;      the pitch by 1 + 4 Punch^2 times the FM envelope; their two phases, which turn back at a
;      threshold that each one's half of its turn moves (the coupling), mirrored when it is on;
;      the noise's envelope: it holds 40 to 70 ms, then falls
;   2  each phase's triangle through the waveshaper 2 t / (1 + |t|), here a polynomial of the
;      fourth degree; the two by 0.6 and 0.25, less 0.1, by the envelope and Snappy's level for
;      the drum, through a low-pass at three times the pitch
;   3  the noise: its generator, a low-pass at 35 times the pitch (q from Snappy), less a
;      low-pass of that at 10 times the pitch, plus 0.1, by its envelope and the FM envelope;
;      the mix and the output's value
;   4  Trig (looked at here: a trigger must last four samples): a strike sets the envelopes, the
;      hold and the phases; else one of four slow jobs in turn: the pitch (Tune's, moved by the
;      Pitch input, a semitone $8000); the envelopes' decays (Decay's, moved by Punch and
;      Snappy); the two one-poles' factors and the coupling; the noise's low-pass.
; What Plaits works out a sample at 48 kHz is the same time or frequency a step here. Ours and
; not Plaits': the waveshaper as a polynomial (within 0.05 of it), Snappy as it is (Plaits':
; 1.1 s - 0.05), one-poles as 1 - exp(-w), a plain strike 0.6 of a full one (Plaits': 0.3), and
; the noise's low-pass stops following the pitch at 7.2 kHz.
; The drum runs at 1/16 of the model's levels, the noise's filter at 1/8.
; X data (84 words):
; [0] whose turn it was, [1] 1, [2] 0.4 of the Accent knob, [3] 0.6: a plain strike, [4] Punch,
; [5] Snappy, [6] the noise envelope's hold, in steps (Decay),
; [7] the noise filter's r / 2 (Snappy), [8] the noise envelope's decay in use,
; [9] the noise's envelope, [10] the drum envelope's decay in use, [11] the drum's envelope,
; [12] 1/168: the FM envelope's decay, [13] the FM envelope, [14] Punch squared,
; [15] the pitch F0', [16] the coupling's reach / 80, [17] -1 with the coupling, else 1,
; [18] the first oscillator's phase / 2, [19] 0.47, [20] the second's,
; [21] the hold's steps left, [22] 0.65, [23] the waveshaper's, [24] five, [25] coeffi-,
; [26] cients, [27] / 16, [28] the first oscillator, shaped, / 16, [29] 0.65 again,
; [30] the waveshaper's, [31] five, [32] again, [33] for the, [34] second, [35] 0.6,
; [36] 0.1 / 16, [37] the drum's level (Snappy), [38] the drum's low-pass's factor,
; [39] the drum / 16, [40] $0343fd: the noise's multiplier, [41] the noise's state,
; [42] the noise's low-pass's states:, [43] its (r + g) / 4, [44] the other state, [45] its h,
; [46] its g / 2, [47] the noise's high-pass's factor, [48] its state, [49] 0.1 / 8,
; [50] the noise's level (Snappy), [51] Level, [52] the output, [53] Trig's last value,
; [54] which slow job was last, [55] 1/6, [56] $00ffff, [57] the cubic's, [58] four,
; [59] coefficients,, [60] 2^f / 2, [61] F0 (Tune), [62] 0.28: 840 Hz,
; [63] 2^-x - 1 = x (a1 + a2 x):, [64] a2, a1, [65] the drum envelope's decay (Decay),
; [66] 2^(7 s / 12) - 1:, [67] its two, [68] 2^(-7 s / 12) - 1:, [69] its two,
; [70] the noise envelope's decay (Decay), [71] the drum's low-pass's,
; [72] factor / 2 in z = 2 F:, [73] three, [74] the noise's high-pass's, [75] factor / 8,
; [76] in z:, [77] four, [78] 0.1, [79] 1/80, [80] 8.75 / 16, [81] the noise filter's g / 2,
; [82] in v:, [83] three.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 135 -> 124 cycles on the chip's dearest way (115 ->
; 109 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:(r3),x0            ;       whose turn it was
    tfr x0,a
    add #<$1,a
    and #<$3,a
    cmp #<$1,a
    move a1,x:(r3)
    blt ph4
    beq ph1
    cmp #<$2,a
    beq ph2
; === 3: the noise, the mix, the output
    lua (r3+$28),r2
    move x:(r2)+,y0         ;       x = x * $0343fd
    move x:(r2),x0
    mpy y0,x0,a
    asr a
    move #$8,y0
    move a0,x0
    tfr x0,a a0,x:(r2)+
    asr #$4,a,a
    add y0,a x:(r2)+,x0     ;       the noise, 0 to 1, / 8
; --- its low-pass: hp = (in - (r + g) s1 - s2) h, bp = s1 + g hp, s1 = bp + g hp, lp = s2 + g bp,
;     s2 = lp + g bp
    move x:(r2)+,y0
    mac -y0,x0,a
    mac -y0,x0,a
    mac -y0,x0,a
    mac -y0,x0,a x:(r2)+,b
    sub b,a x:(r2)+,y1
    move x0,y0              ;       y0 = s1
    move a,x0
    mpy x0,y1,a             ;       hp
    move x:(r2)+,y1
    move a,x0
    mpy x0,y1,a
    asl a                   ;       g hp
    tfr y0,b b,x0           ;       x0 = s2
    add a,b                 ;       b = bp
    add b,a
    move b,y0
    move a,x:(r3+$2a)
    mpy y1,y0,a
    asl a                   ;       g bp
    tfr x0,b
    add a,b                 ;       lp
    move x:(r2)+,y1
    add a,b b,x1
; --- less its own low-pass, plus 0.1, by the two envelopes and Snappy's level
    move b,x:(r3+$2c)
    tfr x1,b x:(r2),a
    sub a,b
    move b,x0
    mac x0,y1,a
    tfr x1,b
    sub a,b a,x:(r2)+
    move x:(r2)+,x0
    add x0,b
    move x:(r3+$9),a
    move b,x0
    move x:(r3+$d),b
    add b,a
    asr a
    move x:(r3+$27),b
    move a,y1
    mpy x0,y1,a
    move x:(r2)+,y1
    move a,x0
; --- the mix: with the drum; by Level, held for the model's step
    mpy x0,y1,a             ;       the noise / 16
    add b,a
    asl #$2,a,a
    move x:(r2)+,y1
    move a,x0
    mpy x0,y1,a
    move a,x:(r2)+
    bra hop
; === 1: the envelopes, the oscillators' phases
ph1:
    lua (r3+$a),r2
    move x:(r2)+,y1
    move x:(r2),x0
    tfr x0,a
    mpy x0,y1,b #$4,y0      ;       1/32
    cmp y0,a
    asr b ifle              ;       under it the drum's envelope falls half as fast
    sub b,a
    move a,x:(r2)+
    move x:(r2)+,y1
    move x:(r2),x0
    tfr x0,a
    mac -x0,y1,a
    move #$40,b
; --- the step, of a phase that is half the turn: F (1 + 4 Punch^2 fm) / 16
    move a,x:(r2)+ a,y0      ;       y0 = the FM envelope
    move x:(r2)+,x0
    mpy y0,x0,a #$8,x0      ;       1/16
    asr #$2,a,a
    add x0,a
    move x:(r2)+,y1
    move a,x0
    mpy x0,y1,a #$20,x1     ;       1/4
; --- the threshold: half a turn, moved by each oscillator's half of its turn (the coupling)
    move x:(r2)+,y0
    move x:(r2)+,y1
    add y0,b a,x0           ;       x0 = the step
    move x:(r2),a
    cmp x1,a
    sub y0,b ifgt
    sub y0,b ifgt
    add y0,b
    move x:(r3+$14),a
    cmp x1,a
    sub y0,b ifgt
    sub y0,b ifgt
    move x:(r2),a
    add x0,a b,y0           ;       y0 = the threshold
    cmp y0,a
    blt keep0
    move #$40,x1            ;       past the threshold: back by a turn, mirrored with the coupling
    sub x1,a
    move a,x1
    mpy y1,x1,a
keep0:
    move a,x:(r2)+
    move x:(r2)+,x1
    mpy x1,x0,a x:(r2),b
    add x0,a                ;       the second's step: 1.47 times
    add b,a
    cmp y0,a
    blt keep1
    move #$40,x1            ;       past the threshold: back by a turn, mirrored with the coupling
    sub x1,a
    move a,x1
    mpy y1,x1,a
keep1:
    move a,x:(r2)+
; --- the noise's envelope: it holds, then falls
    move x:(r2)+,a
    tst a
    beq srun
    sub #<$1,a
    move a1,x:(r3+$15)
    bra hop
srun:
    move x:(r3+$9),x0
    move x:(r3+$8),y1
    tfr x0,a
    mac -x0,y1,a
    move a,x:(r3+$9)
    bra hop
; === 2: the waveshaper, the drum
ph2:
    lua (r3+$16),r2
    move x:(r3+$12),a
    move #$40,b
    sub a,b
    cmp b,a x:(r2)+,y0
    tgt b,a                 ;       the nearer end
    asl #$2,a,a
    sub y0,a
    move x:(r2)+,y1
    move a,x0               ;       x0 = the triangle / 2
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move #$40,b
    move a,x:(r2)+
    move x:(r3+$14),a
    sub a,b
    cmp b,a x:(r2)+,y0
    tgt b,a                 ;       the nearer end
    asl #$2,a,a
    sub y0,a
    move x:(r2)+,y1
    move a,x0               ;       x0 = the triangle / 2
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move #$20,y1            ;       0.25
    move a,x0
    mpy x0,y1,a x:(r2)+,y1
    move x:(r3+$1c),x0
    mac x0,y1,a x:(r2)+,x0
    sub x0,a                ;       0.6 of the first, 0.25 of the second, less 0.1; / 16
    move x:(r3+$b),y1
    move a,x0
    mpy x0,y1,a
    move x:(r2)+,y1
    move a,x0
    mpy x0,y1,a x:(r2)+,y1  ;       a low-pass at three times the pitch
    move x:(r2),b
    sub b,a
    move a,x0
    mac x0,y1,b
    move b,x:(r2)+
hop:
    bra join
; === 4: a strike, or a slow job
ph4:
    lua (r3+$35),r2
    move x:$0,y1            ; @in0  y1 = Trig
    move x:(r2),a          ;       a = its last value
    tst a y1,x:(r2)+
    bgt nohit               ;       Trig was high already
    tfr y1,a
    tst a
    ble nohit               ;       Trig is low
; --- the strike: the envelopes at 0.6 + 0.4 accent, the FM envelope at 1, the phases at 0, the hold
    move x:$0,x0            ; @in1  Accent, as it is now
    tfr x0,b
    tst b
    clr b iflt
    asl #$2,b,b             ;       a full control level (1/4) is 1
    move x:(r3+$1),x0
    cmp x0,b
    tgt x0,b                ;       at most 1
    move x0,x:(r3+$d)
    move b,x0
    move x:(r3+$2),y0             ;       the knob: what an accented strike adds
    mpy y0,x0,b
    move x:(r3+$3),y0           ;       the plain strike
    add y0,b
    clr a
    move b,x:(r3+$b)
    move b,x:(r3+$9)
    move a,x:(r3+$12)
    move a,x:(r3+$14)
    move x:(r3+$6),x0
    move x0,x:(r3+$15)
    bra join
nohit:
    move x:(r2),a
    add #<$1,a
    and #<$3,a
    cmp #<$1,a
    move a1,x:(r2)+
    blt j2
    beq j3
    cmp #<$2,a
    beq j1
; --- the pitch: F0' = F0 * 2^(octaves): the octaves * 2^16 in a word, whole ones above the fraction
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
    move a,x:(r3+$f)
    bra join
; --- the decays in use: the drum's is Decay's by 2^-(Punch^2) and 2^(7 s / 12), the noise's by
;     2^(-7 s / 12), s Snappy
j1:
    lua (r2+$8),r2
    move x:(r3+$4),x0
    mpy x0,x0,a
    move x:(r2)+,y1
    move a,x0               ;       x0 = Punch^2
    move x0,x:(r3+$e)
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a
    move x:(r2)+,y0
    tfr y0,a a,y1
    mac y1,y0,a x:(r2)+,y1
    move x:(r3+$5),x1
    move a,y0
    mpy y1,x1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy y1,x1,a
    tfr y0,a a,y1
    mac y1,y0,a
    move x:(r2)+,y1
    move a,x:(r3+$a)
    mpy y1,x1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy y1,x1,a
    move x:(r2)+,y0
    tfr y0,a a,y1
    mac y1,y0,a
    move a,x:(r3+$8)
    bra join
; --- the one-poles' factors, 1 - exp(-w), polynomials in z = 2 F: the drum's low-pass (w at
;     three times the pitch), the noise's high-pass (ten times)
j2:
    lua (r2+$10),r2
    move x:(r3+$f),a
    asl a
    move x:(r2)+,y1
    move a,x0
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a
    asl a
    move x:(r2)+,y1
    move a,x:(r3+$26)
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a
    asl #$3,a,a
    move x:(r3+$1),b
; --- the coupling: (1 - F / 2)^2 Punch^2, on when over 0.1
    move a,x:(r3+$2f)
    move x:(r3+$f),a
    asr a
    sub a,b
    move x:(r3+$e),x0
    move b,y0
    mpy y0,y0,a
    move a,y0
    mpy y0,x0,a
    move x:(r2)+,y0
    move a,x0               ;       the coupling's reach
    move x:(r2)+,y1
    mpy x0,y1,b #$80,y1     ;       -1: the phases turn back mirrored
    cmp y0,a
    bgt jset
    clr b
    move x:(r3+$1),y1
jset:
    move b,x:(r3+$10)
    move y1,x:(r3+$11)
    bra join
; --- the noise's low-pass at 35 times the pitch, at most 7.2 kHz: g / 2 a polynomial in
;     v = 8.75 F, r from Snappy, h = 1 / (1 + r g + g^2) a division of 14 steps
j3:
    lua (r2+$19),r2
    move x:(r3+$f),x0
    move x:(r2)+,y1
    mpy x0,y1,a #$4d,x0     ;       0.6
    asl #$4,a,a
    cmp x0,a
    tgt x0,a
    move a,x0               ;       x0 = v
    mpy x0,x0,a x:(r2)+,y1
    move x:(r3+$7),x1            ;       r / 2
    move a,y0
    mpy y1,y0,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy y1,y0,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a
    asl a
    move #$10,x0            ;       1/8
    tfr x1,a a,y0           ;       y0 = g / 2
    add y0,a
    asr a
    move y0,x:(r3+$2e)
    move a,x:(r3+$2b)
    mpy x1,y0,a
    mac y0,y0,a
    asr a
    add x0,a                ;       (1 + r g + g^2) / 8 (and the carry is clear for the division)
    tfr x0,a a,x1
    rep #<$e
    div x1,a
    move a0,x0
    tfr x0,a
    asl #$a,a,a
    move a,x:(r3+$2d)
join:
; --- every sample: the output as the model left it
    move x:(r3+$34),b
    lua (r3+$3f),r3
    lua (r3+$15),r3
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
