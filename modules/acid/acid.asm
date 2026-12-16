; Acid (G1-Mods, frame8's variant 19): the TB-303's filter, after Open303's TeeBeeFilter in its TB_303
; mode (Robin Schmidt, MIT; after mystran & kunn).
;   inputs 0 CV, 1 In        output 0 Out
;   parameters 0 Cutoff, 1 Reso, 2 KBT, 3 Drive
; Audio rate. Four coupled leaky integrators with a 150 Hz one-pole highpass in the feedback path,
; run at the G1's 96 kHz; the cutoff and the resonance become the ladder's b0, k and g by the fits
; of Open303's calculateCoefficientsApprox4. Cutoff: 100 Hz .. 20 kHz (7.64 octaves). Reso: r = 0 ..
; 1.4 along the 303's skew (Open303's 100 % is r = 1 and does not self-oscillate; the top of this
; knob does). KBT: how much of CV reaches the cutoff (a pitch CV, one semitone = $8000; KBT 127: an
; octave an octave). Drive: the input's gain, 1 .. 8, into the cubic soft clip at the ladder's
; input, which also keeps the self-oscillation on the rails.
; Per sample:  t = k r y4 ;  hp = HP150(t) ;  y0 = clip(Drive In - hp) ;
;   y1 += 2 b0 (y0 - y1 + y2) ; y2 += b0 (y1 - 2 y2 + y3) ; y3 += b0 (y2 - 2 y3 + y4) ;
;   y4 += b0 (y3 - 2 y4) ;  out = g y4,  g = (1 + r (k/17 - 1)) (1 + r).
; A module costs what its dearest sample costs, so the coefficients are worked out in four turns, one
; a sample, each new 24,000 times a second (a stock filter's rate): F, the cutoff to fx; B, b0 = (n0 +
; n1 fx) / (1 + d1 fx + d2 fx^2), both over 8, one division of 24 steps; K, k over 128, a polynomial of
; the fifth order in u = 4 fx; G, r from Reso, the output's gain and k r for the feedback. The
; sound's own path reads its words in the order they lie in.
; Every word is a fraction: e/8 the octaves above 100 Hz over 8, fx at most 0.147, r over 2, g over 32.
; X data (47 words):
; [0] whose turn it was, [1] the words of all this data, [2] Reso,
; [3] r / 8's cubic in Reso: c3,, [4] c2,, [5] c1, [6] 128/17/8, [7] 1/4, [8] 1/8,
; [9] KBT (fractions, written by their routines), [10] 2/3, [11] Cutoff,
; [12] log2(200) / 8 times 128/127: Cutoff 127 is 20 kHz, [13] 0: 100 Hz,
; [14] log2(200) / 8: 20 kHz, [15] the fraction of e / 8,
; [16] 2^f - 1 = f (c1 + f (c2 + f c3)): c3,, [17] c2,, [18] c1, [19] 1/2,
; [20] 100 Hz / (96 kHz sqrt 2), [21] fx = f / (fs sqrt 2), [22] b0's fit: n1 / 8,, [23] n0 / 8,,
; [24] d2 / 8,, [25] d1 / 16,, [26] 1/8, [27] k / 128's polynomial in u = 4 fx: k5,, [28] k4,,
; [29] k3,, [30] k2,, [31] k1,, [32] k0, [33] k / 128, [34] k r / 256,
; [35] the feedback before its highpass, as it last was,
; [36] the highpass's (1 + x) / 2, x = e^(-2 pi 150 / fs),, [37] and its x,
; [38] the highpass's output, [39] Drive, as (1 + 7 Drive) / 8, [40] 1/3, [41] b0,
; [42] the ladder: y1,, [43] y2,, [44] y3,, [45] y4, [46] g / 32.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 180 -> 168 cycles on the chip's dearest way (153 ->
; 148 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:(r3),x0            ;       whose turn it was
    tfr x0,a
    add #<$1,a
    and #<$3,a
    cmp #<$1,a
    move a1,x:(r3)
    blt tf
    beq tb
    cmp #<$2,a
    beq tk
; === G: r/2 from Reso, k r for the feedback, the output's gain
; --- r/8 = v (c1 + v (c2 + v c3)), v = Reso: 0.175 times the cubic fit of the resonance's skew
;     (1 - e^-3v) / (1 - e^-3), so r runs 0 .. 1.4
    lua (r3+$2),r2
    move x:(r2)+,x0
    move x:(r2)+,y1
    mpy x0,y1,b x:(r2)+,x1
    add x1,b
    move x:(r2)+,x1 b,y1
    mpy x0,y1,b
    add x1,b
    move b,y1
    mpy x0,y1,b             ;       r/8
    asl #$2,b,b
    move x:(r3+$21),x0             ;       x0 = k/128
    move b,y1               ;       y1 = r/2
    mpy x0,y1,a x:(r2)+,y0
    asr b x:(r2)+,x1
; --- g/32 = (g1/8) ((1 + r)/4), g1 = 1 + r (k/17 - 1)
    move a,x:(r3+$22)             ;       k r / 256
    mpy y0,x0,a
    asl a                   ;       (k/17)/4
    sub x1,a
    add x1,b                ;       (1 + r)/4
    move a,x0               ;       (k/17 - 1)/4
    mpy x0,y1,a x:(r2)+,x1
    add x1,a                ;       g1/8
    move b,y1
    move a,x0
    mpy x0,y1,a
    move a,x:(r3+$2e)              ;       g/32
    bra join
; === F: the cutoff: e/8 = Cutoff KCUT + cv KBT 8/3 (cv: 1/4 word = 64 semitones), kept to 0 .. 7.644
;     octaves, and fx = KFX 2^e
tf:
    lua (r3+$9),r2
    move x:$0,y1            ; @in0  y1 = CV
    move x:(r2)+,x1
    mpy y1,x1,a x:(r2)+,y1   ;       cv KBT
    move a,x0
    mpy x0,y1,a x:(r2)+,x0
    asl #$2,a,a             ;       cv KBT 8/3 = octaves / 8
    move x:(r2)+,y1
    mac x0,y1,a x:(r2)+,x0  ;       + the knob
    tst a x:(r2)+,x1
    tmi x0,a                ;       floor: 100 Hz
    cmp x1,a
    tgt x1,a                ;       cap: 20 kHz
    move a,x0               ;       e/8 word = e 2^20
    asr #$14,a,a            ;       o = floor(e)
    add #<$1,a
    move a1,y0              ;       y0 = o + 1
    tfr x0,a x:(r2)+,x1
    and x1,a
    lsl #$3,a               ;       f = frac(e) as a fraction
    move x:(r2)+,y1
    move a1,x0
    mpy x0,y1,b x:(r2)+,x1
    add x1,b
    move x:(r2)+,x1 b,y1
    mpy x0,y1,b
    add x1,b
    move x:(r2)+,x1 b,y1
    mpy x0,y1,b             ;       2^f - 1
    asr b
    add x1,b                ;       2^(f - 1)
    move x:(r2)+,x0 b,y1
    mpy x0,y1,a             ;       KFX 2^(f - 1)
    asl y0,a,a              ;       fx = KFX 2^e
    move a,x:(r2)+
    bra join
; === B: b0 = (n0 + n1 fx) / (1 + d1 fx + d2 fx^2), numerator and denominator over 8
tb:
    lua (r3+$16),r2
    move x:(r3+$15),x0
    move x:(r2)+,y1
    mpy x0,y1,a x:(r2)+,x1
    add x1,a                ;       num/8
    mpy x0,x0,b x:(r2)+,y1    ;       fx^2
    move b,x1
    mpy y1,x1,b x:(r2)+,y1    ;       d2/8 fx^2
    mac x0,y1,b
    mac x0,y1,b x:(r2)+,x1  ;       + d1/8 fx (d1/16 twice)
    add x1,b                ;       den/8
    move b,x0               ;       num/8 < den/8, both positive
    andi #$fe,ccr
    rep #<$18               ;       rep #24 (not in the assembler's table)
    div x0,a
    move a0,x1              ;       b0 (< 0.32: the quotient's top bit is clear)
    move x1,x:(r3+$29)
    bra join
; === K: k/128 = a polynomial in u = 4 fx (Open303's k fit over 128)
tk:
    lua (r3+$1b),r2
    move x:(r3+$15),a
    asl #$2,a,a
    move x:(r2)+,y1
    move a,x0               ;       u
    mpy x0,y1,b x:(r2)+,x1
    add x1,b
    move x:(r2)+,x1 b,y1
    mpy x0,y1,b
    add x1,b
    move x:(r2)+,x1 b,y1
    mpy x0,y1,b
    add x1,b
    move x:(r2)+,x1 b,y1
    mpy x0,y1,b
    add x1,b
    move x:(r2)+,x1 b,y1
    mpy x0,y1,b
    add x1,b                ;       k/128
    move b,x:(r2)+
; === every sample
; --- the feedback: t = k r y4 / 256 through the 150 Hz highpass
join:
    lua (r3+$22),r2
    move x:(r3+$2d),y0
    move x:(r2)+,x0
    mpy y0,x0,a x:(r2),x1    ;       t ; x1 = the t before
    sub x1,a a,x:(r2)+
    move x:(r2)+,y1
    move a,x1
    mpy y1,x1,a x:(r2)+,y0   ;       (1 + x)/2 (t - t[-1])
    move x:(r2),x0
    mac y0,x0,a             ;       + x hp
    move x:$0,x0            ; @in1  x0 = In
    move a,x:(r2)+
; --- y0 = Drive In - feedback, through the soft clip y - y^3/3 (2/3 at the rails)
    asl #$8,a,a             ;       256 hp = the feedback (56 bits: it may pass 1)
    move x:(r2)+,y1
    mpy x0,y1,b x:(r2)+,y1 ;       In (1 + 7 Drive)/8
    asl #$3,b,b
    sub a,b
    move b,x0               ;       clipped to +-1 on the way into the register
    mpy x0,x0,a
    tfr x0,b
    move a,y0
    mpy y0,x0,a             ;       y0^3
    move a,x1
    mac -y1,x1,b
    move x:(r2)+,y1
; --- the ladder (Open303 TB_303, each stage uses the one before it already updated)
    move b,x0               ;       x0 = y0
    tfr x0,b x:(r2),a
    sub a,b
    move x:(r2+$1),y0       ;       y2
    add y0,b                ;       y0 - y1 + y2
    move b,x1
    mpy y1,x1,b
    asl b                   ;       2 b0 (...)
    add a,b
    move b,x0
    tfr y0,a b,x:(r2)+      ;       y1'
    move x:(r2+$1),y0       ;       y3
    tfr x0,b
    sub a,b
    sub a,b
    add y0,b                ;       y1 - 2 y2 + y3
    move b,x1
    mpy y1,x1,b
    add a,b
    move b,x0
    tfr y0,a b,x:(r2)+      ;       y2'
    move x:(r2+$1),y0       ;       y4
    tfr x0,b
    sub a,b
    sub a,b
    add y0,b                ;       y2 - 2 y3 + y4
    move b,x1
    mpy y1,x1,b
    add a,b
    move b,x0
    tfr y0,a b,x:(r2)+      ;       y3'
    tfr x0,b
    sub a,b
    sub a,b                 ;       y3 - 2 y4
    move b,x1
    mpy y1,x1,b
    add a,b
    move b,x:(r2)+            ;       y4'
    move b,x0
; --- out = g y4 = (g/32 y4) << 5
    move x:(r2)+,y1
    mpy x0,y1,a
    asl #$5,a,a
    tfr a,b r3,a
    move x:(r3+$1),x0
    add x0,a
    move a1,r3
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
