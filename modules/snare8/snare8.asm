; Snare8 (G1-Mods, frame8's variant 25): a snare drum after the TR-808's circuit, from Mutable
; Instruments' Plaits (analog_snare_drum.h, Emilie Gillet, MIT): written again here in 24-bit
; fixed point. Its first two modes, the 808's; not its sustain mode.
;   inputs 0 Trig, 1 Accent, 2 Pitch       output 0 Out
;   parameters 0 Tune, 1 Decay, 2 Tone, 3 Snappy, 4 Accent, 5 Level
; As Kick8, the model runs at 24 kHz, a quarter of the G1's rate, a quarter of it each
; sample, and the output holds each value for its four samples. The turns, in order:
;   A  the pulse (1 ms, its height the strike's), its edges, and the first mode: a state variable
;      filter at the pitch that the edges strike, its damping Decay's
;   B  Trig (looked at here: a trigger must last four samples), the second mode, an octave up
;      and struck by the pulse itself, the two summed by Tone's gains; and the noise: a
;      generator's positive half, by an envelope that Decay shortens, by Snappy
;   C  the shell's soft clip (x (27 + x^2) / (27 + 9 x^2), a division of 14 steps), the noise
;      through its band-pass at 16 times the pitch, the mix and the output's next value
;   D  a strike, when Trig rose: the pulse's height is a plain strike's and, on top, the Accent
;      knob's share of the rest times the Accent input, and the noise's envelope starts at that
;      height too (an accent only adds); or else one of four slow jobs in turn: the pitch
;      (Tune's, moved by the Pitch input, a semitone $8000) and Tone's gains; each mode's
;      coefficients (two jobs: r = 1 / (1 + q f) is a division of 20 steps); the noise filter's
;      (three polynomials in the pitch) and the pulse's leak.
; What Plaits' constants are a sample at 48 kHz is kept as areas at 24: the pulse's tail and the
; spike it leaves past its low-pass. Everything of the shell runs at 1/16 of the model's levels
; (its pulse is up to 10), the noise at 1/8, the mix at 1/4. F is the frequency in Hz / 3000.
; A turn reads its words through r2, in the order they lie in, most of them beside an
; instruction that computes; a word of another turn is read by its displacement and must lie
; within 63 words.
; X data (78 words):
; [0] whose turn it was, [1] the pulse's height, [2] 1 - 1.9/2.9: the pulse's decay,
; [3] the pitch F0', [4] what an accent adds to the height (Accent),
; [5] a plain strike's height, 5.1 / 16, [6] 1, [7] Trig's last value,
; [8] the second mode's excitation, [9] the second mode's states:, [10] its (r + g) / 2,
; [11] the other state, [12] its 1 - h, [13] its g, [14] the second mode's gain / 8,
; [15] the first's, [16] the shell / 4, [17] $0343fd: the noise's multiplier,
; [18] the noise's state, [19] the noise envelope's decay (Decay), [20] the noise's envelope / 2,
; [21] Snappy * 0.385, [22] the noise into its filter, / 8, [23] the pulse's steps left,
; [24] the pulse, [25] 6/7: the pulse's low-pass, [26] the pulse's low-pass, [27] 0.006,
; [28] 0.026, [29] the first mode's excitation, [30] the first mode's states:,
; [31] its (r + g) / 2, [32] the other state, [33] its 1 - h, [34] its g,
; [35] the pulse's leak past the modes, [36] the first mode's output and leak, [37] 9/16,
; [38] 27/256, [39] the noise filter's states:, [40] its (r + g) / 4, [41] the other state,
; [42] its h, [43] its g / 2, [44] Snappy, [45] Level, [46] the output, [47] pi / 4,
; [48] q / 2^18 (Decay), [49] 2^-12, [50] pi / 4 again, [51] 2^-12 again, [52] a trigger waiting,
; [53] which slow job was last, [54] 1/6, [55] $00ffff, [56] the cubic's, [57] four,
; [58] coefficients,, [59] 2^f / 2, [60] F0 (Tune), [61] 0.28: 840 Hz, [62] Tone, [63] 4.5 / 8,
; [64] 1.5 / 8, [65] 0.15 / 8, [66] 0.6, [67] the noise filter's g / 2:, [68] three,
; [69] coefficients / 2,, [70] its (r + g) / 4:, [71] four, [72] coeffi-, [73] cients,,
; [74] its h:, [75] four, [76] coefficients, [77] / 2.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 130 -> 122 cycles on the chip's dearest way (112 ->
; 110 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:(r3),x0            ;       whose turn it was
    tfr x0,a
    add #<$1,a
    and #<$3,a
    cmp #<$1,a
    move a1,x:(r3)
    blt phc
    beq phd
    cmp #<$2,a
    beq pha
; === B: Trig, the second mode, the shell's sum, the noise
    lua (r3+$7),r2
    move x:$0,y1            ; @in0  y1 = Trig
    move x:(r2),a          ;       a = its last value
    tst a y1,x:(r2)+
    bgt nohit               ;       Trig was high already
    tfr y1,a
    tst a
    ble nohit               ;       Trig is low
    move y1,x:(r3+$34)          ;       a trigger, for turn D
nohit:
    move x:(r2)+,a
    move x:(r2)+,x0
    move x:(r2)+,y0
    mac -y0,x0,a
    mac -y0,x0,a x:(r2)+,b    ;       - (r + g) s1
    sub b,a x:(r2)+,y1         ;       - s2
    move x0,y0              ;       y0 = s1
    move a,x0
    mac -x0,y1,a            ;       times h
    move x:(r2)+,x1 a,y1
    mpy y1,x1,a b,y1        ;       g hp; y1 = s2
    tfr y0,b
    add a,b                 ;       b = bp
    add b,a
    tfr y1,b b,x0           ;       x0 = bp
    move a,x:(r3+$9)
    mpy x1,x0,a             ;       g bp
    add a,b
    add a,b
    move x:(r3+$8),y1
    move x:(r3+$23),y0
    tfr x0,a
    mac y1,y0,a             ;       bp and the pulse's leak
    move x:(r2)+,y1
    move a,x0
    mpy x0,y1,a x:(r2)+,y0
    move x:(r3+$24),x0
    mac y0,x0,a             ;       the two modes by Tone's gains
    asl #$5,a,a
    move b,x:(r3+$b)
    move a,x:(r2)+            ;       the shell / 4
; --- the noise: x = x * $0343fd, its positive half, by the envelope and Snappy
    move x:(r2)+,y0
    move x:(r2),x0
    mpy y0,x0,a
    asr a
    move a0,x:(r2)+
    move x:(r2)+,y1
    move x:(r2),y0
    tfr y0,b a0,x0
    mac -y1,y0,b
    mpy y0,x0,a
    tst a b,x:(r2)+
    clr a iflt
    move x:(r2)+,y1
    move a,x0
    mpy x0,y1,a
    move a,x:(r2)+
    bra hop
; === A: the pulse and the first mode
; --- Q45/Q46: the pulse at its height, its last step 1 lower, then its decay
pha:
    lua (r3+$17),r2
    move x:(r2)+,a
    tst a
    beq pdecay
    sub #<$1,a
    move x:(r3+$1),b             ;       the height / 16
    move a1,x:(r3+$17)
    tst a #$8,x0            ;       1/16
    sub x0,b ifeq
pdone:
    move b,x:(r2)+ b,y1    ;       y1 = the pulse
; --- the first mode is struck by the pulse less its low-pass, and a little of the pulse; the
;     second by the pulse
    move x:(r2)+,y0
    move x:(r2),a
    sub a,b
    move b,x0
    mac y0,x0,a
    move a,x:(r2)+ a,y0
    tfr y1,a x:(r2)+,x0
    sub y0,a
    mac x0,y1,a x:(r2)+,x0  ;       a = the first mode's excitation
    mpy x0,y1,b
    move a,x:(r2)+
    move b,x:(r3+$8)
    move x:(r2)+,x0
    move x:(r2)+,y0
    mac -y0,x0,a
    mac -y0,x0,a x:(r2)+,b    ;       - (r + g) s1
    sub b,a x:(r2)+,y1         ;       - s2
    move x0,y0              ;       y0 = s1
    move a,x0
    mac -x0,y1,a            ;       times h
    move x:(r2)+,x1 a,y1
    mpy y1,x1,a             ;       g hp
    tfr y0,b b,y1           ;       y1 = s2
    add a,b                 ;       b = bp
    add b,a
    tfr y1,b b,x0           ;       x0 = bp
    move a,x:(r3+$1e)
    mpy x1,x0,a             ;       g bp
    add a,b
    add a,b
    move x:(r3+$1d),y1
    tfr x0,a x:(r2)+,y0
    mac y1,y0,a             ;       bp and the pulse's leak
    move b,x:(r3+$20)
    move a,x:(r2)+
    bra hop
pdecay:
    move x:(r3+$18),x0
    move x:(r3+$2),y0
    tfr x0,b
    mac -y0,x0,b
    bra pdone
; === C: the shell's soft clip, the noise's filter, the mix, the output's next value
; --- y = x R, R = (27 + x^2) / (27 + 9 x^2); with X = x / 4 and u = X^2:
;     R / 2 = (27/512 + u / 32) / (27/256 + 9 u / 16)
phc:
    lua (r3+$25),r2
    move x:(r3+$10),x0
    mpy x0,x0,a x:(r2)+,y0  ;       u
    move a,y1
    mpy y1,y0,b x:(r2)+,y0
    add y0,b
    asr #$5,a,a
    tfr y0,b b,x1           ;       the divisor
    asr b
    add b,a                 ;       (and the carry is clear for the division)
    move a,y1
    tfr y1,a                ;       nothing below the word: the quotient's 14 bits are alone in a0
    rep #<$e
    div x1,a
    move a0,y1              ;       R / 2 * 2^13
    mpy x0,y1,a
    asl #$b,a,a
    move x:(r2)+,x0
; --- the noise's band-pass: hp = (in - (r + g) s1 - s2) h, bp = s1 + g hp, s1 = bp + g hp,
;     s2 = s2 + 2 g bp
    move a,x1               ;       x1 = the clipped shell / 4
    move x:(r3+$16),a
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
    move b,y0               ;       y0 = bp
    move a,x:(r3+$27)
    mpy y1,y0,a
    asl #$2,a,a             ;       2 g bp
    tfr x0,b
    add a,b
    tfr x1,a x:(r2)+,y1
; --- the mix: the noise, and the shell less Snappy's share of it
    move b,x:(r3+$29)
    mac -y1,x1,a
    add y0,a
    add y0,a                ;       the model's level / 4
; --- the output: by Level, held for the model's step
    move x:(r2)+,y1
    move a,x0
    mpy x0,y1,a
    move a,x:(r2)+
hop:
    bra join
; === D's slow jobs for the two modes
jr0:
    lua (r3+$2f),r2
    move x:(r3+$3),y1
    move x:(r2)+,x1
    mpy y1,x1,a x:(r2)+,x0
    asr a                   ;       g = pi F / 8
    mpy x0,y1,a x:(r2)+,x0 a,y0 ;       q f / 4096 ...
    asl #$2,a,a
    add x0,a                ;       (1 + q f) / 4096 (and the carry is clear for the division)
    move y0,x:(r3+$22)
    tfr x0,a a,x1
    rep #<$14
    div x1,a
    tfr y0,b
    move a0,x1              ;       x1 = r * 2^-4
    mpy x1,y0,a
    asl #$4,a,a
    mac y0,y0,a             ;       e = r g + g^2
    asr b
    move a,x0
    mac -x0,x0,a            ;       1 - h = e - e^2
    move a,x:(r3+$21)
    tfr x1,a
    asl #$3,a,a             ;       r / 2
    add b,a
    move a,x:(r3+$1f)
    bra join
jr1:
    lua (r3+$32),r2
    move x:(r3+$3),y1
    move x:(r2)+,x1
    mpy y1,x1,a x:(r2)+,x0 ;       g = pi F / 4: the second mode is an octave up
    move x:(r3+$30),x1
    mpy y1,x1,a a,y0        ;       ... and a quarter of the q
    asl a
    add x0,a                ;       (1 + q f) / 4096 (and the carry is clear for the division)
    move y0,x:(r3+$d)
    tfr x0,a a,x1
    rep #<$14
    div x1,a
    tfr y0,b
    move a0,x1              ;       x1 = r * 2^-4
    mpy x1,y0,a
    asl #$4,a,a
    mac y0,y0,a             ;       e = r g + g^2
    asr b
    move a,x0
    mac -x0,x0,a            ;       1 - h = e - e^2
    move a,x:(r3+$c)
    tfr x1,a
    asl #$3,a,a             ;       r / 2
    add b,a
    move a,x:(r3+$a)
    bra join
; === D: a strike, or a slow job
phd:
    lua (r3+$34),r2
    move x:(r2)+,a
    tst a
    beq jobs
; --- the strike: the pulse starts, its height and the noise envelope's from the Accent input
    clr a
    move x:$0,x0            ; @in1  Accent, as it is now
    move a,x:(r3+$34)
    add #<$18,a             ;       24 steps: 1 ms of pulse
    tfr x0,b
    move a1,x:(r3+$17)
    tst b
    clr b iflt
    asl #$2,b,b             ;       a full control level (1/4) is 1
    move x:(r3+$6),x0
    cmp x0,b
    tgt x0,b                ;       at most 1
    move x:(r3+$4),y0             ;       the knob: what an accented strike adds
    move b,x0
    mpy y0,x0,b
    move x:(r3+$5),y0           ;       the plain strike's height
    add y0,b
    move #$66,y0            ;       0.8: the envelope / 2 is the height / 10
    move b,x0
    mpy y0,x0,a
    asl a
    move b,x:(r3+$1)
    move a,x:(r3+$14)
    bra join
jobs:
    move x:(r2),a
    add #<$1,a
    and #<$3,a
    cmp #<$1,a
    move a1,x:(r2)+
    blt jn
    beq jr0
    cmp #<$2,a
    beq jr1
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
    move x:(r2)+,x0
; --- Tone: the first mode by 1.5 + 4.5 (1 - t)^2, the second by 2 t + 0.15; / 8
    move a,x:(r3+$3)
    move x:(r3+$6),a
    sub x0,a x:(r2)+,y1
    move a,y0
    mpy y0,y0,a x:(r2)+,b
    move a,y0
    mpy y1,y0,a
    add b,a
    move a,x:(r3+$f)
    tfr x0,a x:(r2)+,y0
    asr #$2,a,a
    add y0,a
    move a,x:(r3+$e)
    bra join
; --- the noise filter's coefficients, polynomials in v = 4 F (at most 0.6), and the pulse's leak
jn:
    lua (r2+$c),r2
    move x:(r3+$3),a
    asl #$2,a,a
    move x:(r2)+,x0
    cmp x0,a
    tgt x0,a
    move a,x0               ;       x0 = v
    mpy x0,x0,a x:(r2)+,y1
    move a,y0               ;       y0 = v^2
    mpy y1,y0,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy y1,y0,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    asl a
    move a,x:(r3+$2b)            ;       g / 2 = v (a0 + a1 v^2 + a2 v^4)
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a x:(r2)+,y1
    move #$19,y0            ;       0.2
    move a,x:(r3+$28)            ;       (r + g) / 4
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    move a,y1
    mpy x0,y1,a x:(r2)+,y1
    add y1,a
    asl a
    move x:(r3+$2c),x0
    move a,x:(r3+$2a)             ;       h
    mpy x0,x0,b #$d,y1      ;       0.1
    mpy y0,x0,a
    move b,x0
    mac -x0,y1,a
    move a,x:(r3+$23)          ;       0.1 s (2 - s)
join:
; --- every sample: the output as the model left it
    move x:(r3+$2e),b
    lua (r3+$3f),r3
    lua (r3+$f),r3
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
