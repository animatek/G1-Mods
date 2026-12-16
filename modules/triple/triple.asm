; Triple (G1-Mods, frame8's variant 21): three oscillators of one shape at three pitches, after
; Braids' TRIPLE SAW, SQUARE, TRIANGLE and SINE (Mutable Instruments, MIT).
;   inputs 0 Master, 1 Int2 CV, 2 Int3 CV        output 0 Out
;   parameters 0 Pitch, 1 Fine, 2 Shape (0 saw, 1 square, 2 triangle, 3 sine), 3 Int2, 4 Int3,
;   5 Level, 6 Clean (0 or 1)
; Audio rate. A slave oscillator: Master brings the master's increment (a MasterOsc's; E4's,
; 329.6 Hz, when nothing is plugged in). Oscillator 1 is at Pitch and Fine, 2 and 3 that plus an
; interval each from Braids' table: 65 steps from two octaves down to two up, in semitones with
; small detunes around the unison (Int 64; two knob steps a table entry, in between by a straight
; line; the CVs add, 4 times). The three are mixed 4/8 + 5/8 + 5/8 and clipped (saw, square) or
; 21/64 each (triangle, sine), times Level, at an oscillator's level.
; The pitches add as octaves, so each increment is M 2^e on the DSP: e's whole part a shift, its
; fraction by a cubic for 2^f - 1.
; Clean: saw and square are band-limited by a differentiated parabola (the square is saw(u) -
; saw(u + 1), both parabolas before the one differentiation): the difference of u^2 from the
; sample before, over 4 inc, doubled. Triangle and sine are as they are.
; A module costs what its dearest sample costs. So the pitches are worked out in eight turns, one
; a sample (12,000 times a second each: the master's word is taken in the first): 0 the first
; oscillator's octaves and increment, 1 its inverse; 2 the second's interval, 3 its increment, 4 its
; inverse; 5, 6, 7 the third's, and in 7 the three increments are taken together. An inverse is of four increments, as a shift that makes them 1/2 ..
; 1 and a quarter over that (one division of 16 steps a turn), so the sample's path multiplies. And
; the sample's path is one of six (saw and square each plain or band-limited, triangle, sine),
; chosen by one jump whose distance turn 1 takes from a table at Shape and Clean, as turn 4 takes
; the mix's two weights: the three oscillators one after the other, the second and third first,
; each leaving half its value.
; X data (63 words; after them the 65 intervals as e/16, the paths' eight distances and the mix's eight weights):
; [0] this sample's turn, as its distance from the jump,
; [1] the shape's path, as its distance from its jump,
; [2] the master's word, as the first turn found it, [3] e/16: the first oscillator's octaves,,
; [4] the second's,, [5] the third's, [6] Shape (a whole number),
; [7] Clean (0 or 1), written by their routines,
; [8] where the paths' distances are (after the intervals: two a shape, plain and band-limited),,
; [9] where the mix's weights are (after those: two a shape), [10] -1 (and + 1 round the phase),
; [11] -1/2, [12] 0.225: the parabolic sine's correction,
; [13] the words of all this data, the intervals' table after it, [14] an inverse: 1/4,
; [15] turn 0: the next turn's distance,, [16] Pitch,
; [17] 2/3: (v - 64)/128 of it is (v - 64)/12 octaves, over 16, [18] Fine,
; [19] cents to octaves over 16, [20] a power of two: 8,, [21] the fraction of e/16,,
; [22] 2^f - 1 = f (c1 + f (c2 + f c3)): c3,, [23] c2,, [24] c1,, [25] 1/2 (a knob's middle too),
; [26] turn 1: the next turn's distance,, [27] turn 2: the next turn's distance,,
; [28] an interval: 0,, [29] Int2, [30] 1,, [31] where the intervals' table is,,
; [32] an interval knob's fraction, 17 bits, [33] turn 3: the next turn's distance,,
; [34] turn 4: the next turn's distance,, [35] turn 5: the next turn's distance,, [36] Int3,
; [37] turn 6: the next turn's distance,, [38] turn 7: the next turn's distance,
; [39] oscillator 2's increment as its turn worked it out,
; [40] oscillator 3's increment as its turn worked it out,
; [41] oscillator 1's increment as its turn worked it out, [42] oscillator 2: its increment,,
; [43] its phase, [44] oscillator 3: its increment,, [45] its phase,
; [46] oscillator 1: its increment,, [47] its phase,
; [48] the mix: the first oscillator's weight,, [49] the other two's, [50] Level,
; [51] oscillator 2's last parabola,, [52] its low word,,
; [53] the shift that makes four increments 1/2 .. 1,, [54] a quarter over that,
; [55] oscillator 3's last parabola,, [56] its low word,,
; [57] the shift that makes four increments 1/2 .. 1,, [58] a quarter over that,
; [59] oscillator 1's last parabola,, [60] its low word,,
; [61] the shift that makes four increments 1/2 .. 1,, [62] a quarter over that.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it. r1 goes through the table, and through the band-limited shapes' words.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 215 -> 193 cycles on the chip's dearest way (175 ->
; 162 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,x0            ; @in0  x0 = the master's increment, four times
    move x:(r3),r1          ;       the turn's word, the way to its code: straight into r1
jumpt:
    bra r1                  ;       @to t0 t1 t2 t3 t4 t5 t6 t7
; === turn 0: e/16 = (Pitch - 64) / 12 + (Fine - 64) / 1200 octaves, and the first oscillator's increment
t0:
    lua (r3+$f),r2
    move x0,x:(r3+$2)
    move x:(r2)+,x1
    move x1,x:(r3)
    move x:(r2)+,a
    move x:(r3+$19),x1
    sub x1,a x:(r2)+,y1
    move a,x0
    mpy x0,y1,a x:(r2)+,b
    sub x1,b x:(r2)+,y1
    move x:(r2)+,x1
    move b,x0
    mac x0,y1,a
    move a,x:(r3+$3)
    move a,x0
    asr #$13,a,a            ;       floor(e) = o
    add x1,a
    move a1,y0              ;       y0 = o + 8: the shift
    tfr x0,a x:(r2)+,x1
    and x1,a
    lsl #$4,a               ;       f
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
    add x1,b
    move x:(r3+$2),x0
    move b,y1               ;       r = 2^(f - 1)
    mpy x0,y1,a
    asl y0,a,a
    asr #$8,a,a
    move a,x:(r3+$29)          ;       the increment
    bra join
; === turn 1: oscillator 1's four increments as a shift and their inverse, for the band-limited shapes
t1:
    lua (r3+$1a),r2
    move x:(r3+$29),a
    asl #$2,a,a             ;       4 inc
    move x:(r2)+,x1
    move x1,x:(r3)
    clb a,b
    normf b1,a              ;       1/2 .. 1
    move b1,x:(r3+$3d)
    move a,x0
    move x:(r3+$e),a
    andi #$fe,ccr
    rep #<$10               ;       rep #16 (not in the assembler's table)
    div x0,a                ;       1/4 over it, 16 bits in a0 (the first is the sign's)
    move r3,b
    move a0,a               ;       a0 = 8 bits left of the dividend, 16 of the quotient
    lsl #$8,a               ;       a1 = the quotient (the leftover bits fall off): 1/4 .. 1/2
    move a1,x1
; --- and the shape's path: its distance from the table, at 2 Shape + Clean
    move x1,x:(r3+$3e)
    move x:(r3+$6),a
    lsl #$1,a
    move x:(r3+$7),x1
    add x1,a
    add a,b
    move x:(r3+$8),x1
    add x1,b
    move b1,r1
    nop
    move x:(r1),x1
    move x1,x:(r3+$1)
    bra join
; === turn 2: oscillator 2's interval: w = clamp(Int + 4 cv), the table at w >> 17, a straight line to the next
t2:
    lua (r3+$1b),r2
    move x:$0,y1            ; @in1  y1 = Int2 CV
    tfr y1,b
    asl #$2,b,b
    move x:(r2)+,x1
    move x1,x:(r3)
    tst b x:(r2)+,x1
    tmi x1,b
    move x:(r2)+,a
    add b,a x:(r2)+,x1
    cmp x1,a
    tgt x1,a
    move a,x0               ;       w
    lsr #$11,a
    move r3,b
    add a,b x:(r2)+,x1
    add x1,b
    tfr x0,a x:(r2)+,x1
    and x1,a b1,r1          ;       r1 at the table's entry
    lsl #$6,a
    move a1,y0              ;       how far to the next entry
    move x:(r1)+,a
    move x:(r1),b
    sub a,b
    move b,x1
    mpy x1,y0,b
    add a,b                 ;       the interval, octaves / 16
    move x:(r3+$3),a
    add b,a
    move a,x:(r3+$4)
    bra join
; === turn 3: the second oscillator's increment
t3:
    lua (r3+$21),r2
    move x:(r3+$4),a
    move x:(r3+$16),y1
    move x:(r2)+,x1
    move x1,x:(r3)
    move a,x0
    asr #$13,a,a            ;       floor(e) = o
    move x:(r3+$14),x1
    add x1,a
    move x:(r3+$15),x1
    tfr x0,a a1,y0          ;       y0 = o + 8: the shift
    and x1,a
    lsl #$4,a               ;       f
    move x:(r3+$17),x1
    move a1,x0
    mpy x0,y1,b
    add x1,b
    move x:(r3+$18),x1
    move b,y1
    mpy x0,y1,b
    add x1,b
    move x:(r3+$19),x1
    move b,y1
    mpy x0,y1,b             ;       2^f - 1
    asr b
    add x1,b
    move x:(r3+$2),x0
    move b,y1               ;       r = 2^(f - 1)
    mpy x0,y1,a
    asl y0,a,a
    asr #$8,a,a
    move a,x:(r3+$27)          ;       the increment
    bra join
; === turn 4: oscillator 2's four increments as a shift and their inverse, for the band-limited shapes
t4:
    lua (r3+$22),r2
    move x:(r3+$27),a
    asl #$2,a,a             ;       4 inc
    move x:(r2)+,x1
    move x1,x:(r3)
    clb a,b
    normf b1,a              ;       1/2 .. 1
    move b1,x:(r3+$35)
    move a,x0
    move x:(r3+$e),a
    andi #$fe,ccr
    rep #<$10               ;       rep #16 (not in the assembler's table)
    div x0,a                ;       1/4 over it, 16 bits in a0 (the first is the sign's)
    move r3,b
    move a0,a               ;       a0 = 8 bits left of the dividend, 16 of the quotient
    lsl #$8,a               ;       a1 = the quotient (the leftover bits fall off): 1/4 .. 1/2
    move a1,x1
; --- and the mix's two weights for the shape
    move x1,x:(r3+$36)
    move x:(r3+$6),a
    lsl #$1,a
    add a,b
    move x:(r3+$9),x1
    add x1,b
    move b1,r1
    nop
    move x:(r1)+,x1
    move x1,x:(r3+$30)
    move x:(r1),x1
    move x1,x:(r3+$31)
    bra join
; === turn 5: oscillator 3's interval: w = clamp(Int + 4 cv), the table at w >> 17, a straight line to the next
t5:
    lua (r3+$23),r2
    move x:$0,y1            ; @in2  y1 = Int3 CV
    tfr y1,b
    asl #$2,b,b
    move x:(r2)+,x1
    move x1,x:(r3)
    move x:(r3+$1c),x1
    tst b x:(r2)+,a
    tmi x1,b
    add b,a
    move x:(r3+$1e),x1
    cmp x1,a
    tgt x1,a
    move a,x0               ;       w
    lsr #$11,a
    move r3,b
    add a,b
    move x:(r3+$1f),x1
    add x1,b
    tfr x0,a
    move x:(r3+$20),x1
    and x1,a b1,r1          ;       r1 at the table's entry
    lsl #$6,a
    move a1,y0              ;       how far to the next entry
    move x:(r1)+,a
    move x:(r1),b
    sub a,b
    move b,x1
    mpy x1,y0,b
    add a,b                 ;       the interval, octaves / 16
    move x:(r3+$3),a
    add b,a
    move a,x:(r3+$5)
    bra join
; === turn 6: the third oscillator's increment
t6:
    lua (r3+$25),r2
    move x:(r3+$5),a
    move x:(r3+$16),y1
    move x:(r2)+,x1
    move x1,x:(r3)
    move a,x0
    asr #$13,a,a            ;       floor(e) = o
    move x:(r3+$14),x1
    add x1,a
    move x:(r3+$15),x1
    tfr x0,a a1,y0          ;       y0 = o + 8: the shift
    and x1,a
    lsl #$4,a               ;       f
    move x:(r3+$17),x1
    move a1,x0
    mpy x0,y1,b
    add x1,b
    move x:(r3+$18),x1
    move b,y1
    mpy x0,y1,b
    add x1,b
    move x:(r3+$19),x1
    move b,y1
    mpy x0,y1,b             ;       2^f - 1
    asr b
    add x1,b
    move x:(r3+$2),x0
    move b,y1               ;       r = 2^(f - 1)
    mpy x0,y1,a
    asl y0,a,a
    asr #$8,a,a
    move a,x:(r3+$28)          ;       the increment
    bra join
; === turn 7: oscillator 3's four increments as a shift and their inverse, for the band-limited shapes
t7:
    lua (r3+$26),r2
    move x:(r3+$28),a
    asl #$2,a,a             ;       4 inc
    move x:(r2)+,x1
    move x1,x:(r3)
    clb a,b
    normf b1,a              ;       1/2 .. 1
    move b1,x:(r3+$39)
    move a,x0
    move x:(r3+$e),a
    andi #$fe,ccr
    rep #<$10               ;       rep #16 (not in the assembler's table)
    div x0,a                ;       1/4 over it, 16 bits in a0 (the first is the sign's)
    move x:(r2)+,x1
    move x1,x:(r3+$2a)
    move a0,a               ;       a0 = 8 bits left of the dividend, 16 of the quotient
    lsl #$8,a               ;       a1 = the quotient (the leftover bits fall off): 1/4 .. 1/2
; --- and the three increments are taken, all in this one sample: the oscillators stay where they are against
;     each other however the pitch moves
    move a1,x1
    move x1,x:(r3+$3a)
    move x:(r2)+,x1
    move x1,x:(r3+$2c)
    move x:(r2)+,x1
    move x1,x:(r3+$2e)
; === every sample: the shape's path
join:
    move x:(r3+$1),a
    move a1,r1
jumps:
    bra r1                  ;       @to sawr sqr sawc sqc tri sine
; --- a saw, band-limited
sawc:
    lua (r3+$2a),r2
    lua (r3+$33),r1
    move x:(r2)+,x1
    move x:(r2),a
    add x1,a                ;       phase += inc (wraps in a1)
    move a1,x0              ;       u, the signed phase
    mpy x0,x0,b a1,x:(r2)+  ;       p = u^2
    move x:(r1),a           ;       the p before (48 bits; a square's is negative half the time)
    move b1,x:(r1)+
    move x:(r1),a0
    sub a,b b0,x:(r1)+      ;       D = p - p'
    move x:(r1)+,x1
    normf x1,b              ;       by the shift,
    move x:(r2)+,x1
    move x:(r2),a
    add x1,a b,x0           ;       phase += inc (wraps in a1)
    move x:(r1)+,x1
    mpy x1,x0,b a1,x:(r2)+  ;       times a quarter over four increments made 1/2 .. 1,
    asl #$2,b,b             ;       is D / (4 inc): half of the value
    move a1,x0              ;       u, the signed phase
    mpy x0,x0,b b,y0        ;       p = u^2
    move x:(r1),a           ;       the p before (48 bits; a square's is negative half the time)
    move b1,x:(r1)+
    move x:(r1),a0
    sub a,b b0,x:(r1)+      ;       D = p - p'
    move x:(r1)+,x1
    normf x1,b              ;       by the shift,
    move x:(r2)+,x1
    move x:(r2),a
    add x1,a b,x0           ;       phase += inc (wraps in a1)
    move x:(r1)+,x1
    mpy x1,x0,b a1,x:(r2)+  ;       times a quarter over four increments made 1/2 .. 1,
    asl #$2,b,b             ;       is D / (4 inc): half of the value
    add y0,b
    move a1,x0              ;       u, the signed phase
    mpy x0,x0,b b,y0        ;       half of the second and third together; p = u^2
    move x:(r1),a           ;       the p before (48 bits; a square's is negative half the time)
    move b1,x:(r1)+
    move x:(r1),a0
    sub a,b b0,x:(r1)+      ;       D = p - p'
    move x:(r1)+,x1
    normf x1,b              ;       by the shift,
    move x:(r1)+,x1
    move b,x0
    mpy x1,x0,b             ;       times a quarter over four increments made 1/2 .. 1,
    asl #$2,b,b             ;       is D / (4 inc): half of the value
    move b,x0               ;       half of the first
    bra mix
; --- a square, band-limited
sqc:
    lua (r3+$2a),r2
    lua (r3+$33),r1
    move x:(r3+$a),y1
    move x:(r2)+,x1
    move x:(r2),a
    add x1,a                ;       phase += inc (wraps in a1)
    move a1,x0              ;       u, the signed phase
    mpy x0,x0,b a1,x:(r2)+
    tfr x0,a
    add y1,a
    move a1,x0              ;       u + 1 (mod 2)
    mac -x0,x0,b            ;       p = u^2 - (u + 1)^2
    move x:(r1),a           ;       the p before (48 bits; a square's is negative half the time)
    move b1,x:(r1)+
    move x:(r1),a0
    sub a,b b0,x:(r1)+      ;       D = p - p'
    move x:(r1)+,x1
    normf x1,b              ;       by the shift,
    move x:(r2)+,x1
    move x:(r2),a
    add x1,a b,x0           ;       phase += inc (wraps in a1)
    move x:(r1)+,x1
    mpy x1,x0,b a1,x:(r2)+  ;       times a quarter over four increments made 1/2 .. 1,
    asl #$2,b,b             ;       is D / (4 inc): half of the value
    move a1,x0              ;       u, the signed phase
    mpy x0,x0,b b,y0
    tfr x0,a
    add y1,a
    move a1,x0              ;       u + 1 (mod 2)
    mac -x0,x0,b            ;       p = u^2 - (u + 1)^2
    move x:(r1),a           ;       the p before (48 bits; a square's is negative half the time)
    move b1,x:(r1)+
    move x:(r1),a0
    sub a,b b0,x:(r1)+      ;       D = p - p'
    move x:(r1)+,x1
    normf x1,b              ;       by the shift,
    move x:(r2)+,x1
    move x:(r2),a
    add x1,a b,x0           ;       phase += inc (wraps in a1)
    move x:(r1)+,x1
    mpy x1,x0,b a1,x:(r2)+  ;       times a quarter over four increments made 1/2 .. 1,
    asl #$2,b,b             ;       is D / (4 inc): half of the value
    add y0,b
    move a1,x0              ;       u, the signed phase
    mpy x0,x0,b b,y0        ;       half of the second and third together
    tfr x0,a
    add y1,a
    move a1,x0              ;       u + 1 (mod 2)
    mac -x0,x0,b            ;       p = u^2 - (u + 1)^2
    move x:(r1),a           ;       the p before (48 bits; a square's is negative half the time)
    move b1,x:(r1)+
    move x:(r1),a0
    sub a,b b0,x:(r1)+      ;       D = p - p'
    move x:(r1)+,x1
    normf x1,b              ;       by the shift,
    move x:(r1)+,x1
    move b,x0
    mpy x1,x0,b             ;       times a quarter over four increments made 1/2 .. 1,
    asl #$2,b,b             ;       is D / (4 inc): half of the value
    move b,x0               ;       half of the first
    bra mix
; --- a saw as it is: v = u
sawr:
    lua (r3+$2a),r2
    move x:(r2)+,x1
    move x:(r2),a
    add x1,a                ;       phase += inc (wraps in a1)
    move a1,x0              ;       u, the signed phase
    tfr x0,b a1,x:(r2)+
    asr b                   ;       half of u
    move x:(r2)+,x1
    move x:(r2),a b,y0
    add x1,a                ;       phase += inc (wraps in a1)
    move a1,x0              ;       u, the signed phase
    tfr x0,b a1,x:(r2)+
    asr b                   ;       half of u
    add y0,b
    move x:(r2)+,x1
    move x:(r2),a b,y0      ;       half of the second and third together
    add x1,a                ;       phase += inc (wraps in a1)
    move a1,x0              ;       u, the signed phase
    tfr x0,b a1,x:(r2)+
    asr b                   ;       half of u
    move b,x0               ;       half of the first
    bra mix
; --- a square as it is: the phase's sign
sqr:
    lua (r3+$2a),r2
    move x:(r3+$19),y1
    move x:(r2)+,x1
    move x:(r2),a
    add x1,a                ;       phase += inc (wraps in a1)
    move a1,x0              ;       u, the signed phase
    tfr x0,b a1,x:(r2)+
    tst b
    tfr y1,b
    move x:(r3+$b),x1
    tmi x1,b                ;       half of the phase's sign
    move x:(r2)+,x1
    move x:(r2),a b,y0
    add x1,a                ;       phase += inc (wraps in a1)
    move a1,x0              ;       u, the signed phase
    tfr x0,b a1,x:(r2)+
    tst b
    tfr y1,b
    move x:(r3+$b),x1
    tmi x1,b                ;       half of the phase's sign
    add y0,b
    move x:(r2)+,x1
    move x:(r2),a b,y0      ;       half of the second and third together
    add x1,a                ;       phase += inc (wraps in a1)
    move a1,x0              ;       u, the signed phase
    tfr x0,b a1,x:(r2)+
    tst b
    tfr y1,b
    move x:(r3+$b),x1
    tmi x1,b                ;       half of the phase's sign
    move b,x0               ;       half of the first
    bra mix
; --- a triangle: 2|u| - 1
tri:
    lua (r3+$2a),r2
    move x:(r3+$19),y1
    move x:(r2)+,x1
    move x:(r2),a
    add x1,a                ;       phase += inc (wraps in a1)
    move a1,x0              ;       u, the signed phase
    tfr x0,b a1,x:(r2)+
    abs b
    sub y1,b                ;       |u| - 1/2: half of 2|u| - 1
    move x:(r2)+,x1
    move x:(r2),a b,y0
    add x1,a                ;       phase += inc (wraps in a1)
    move a1,x0              ;       u, the signed phase
    tfr x0,b a1,x:(r2)+
    abs b
    sub y1,b                ;       |u| - 1/2: half of 2|u| - 1
    add y0,b
    move x:(r2)+,x1
    move x:(r2),a b,y0      ;       half of the second and third together
    add x1,a                ;       phase += inc (wraps in a1)
    move a1,x0              ;       u, the signed phase
    tfr x0,b a1,x:(r2)+
    abs b
    sub y1,b                ;       |u| - 1/2: half of 2|u| - 1
    move b,x0               ;       half of the first
    bra mix
; --- a sine: s = 4 u (1 - |u|), s' = s + 0.225 (s|s| - s)
sine:
    lua (r3+$2a),r2
    move x:(r3+$c),y1
    move x:(r3+$1e),b
    move x:(r2)+,x1
    move x:(r2),a
    add x1,a                ;       phase += inc (wraps in a1)
    move a1,x0              ;       u, the signed phase
    tfr x0,a a1,x:(r2)+
    abs a
    sub a,b
    move b,x1               ;       1 - |u|
    mpy x1,x0,a
    asl #$2,a,a
    abs a a,x0              ;       s = 4 u (1 - |u|)
    tfr x0,b a,x1
    mpy x1,x0,a             ;       s|s|
    sub b,a
    move a,x1
    mpy y1,x1,a             ;       0.225 (s|s| - s)
    add x0,a
    asr a
    tfr a,b
    move x:(r2)+,x1
    move x:(r2),a b,y0
    add x1,a                ;       phase += inc (wraps in a1)
    move a1,x0              ;       u, the signed phase
    tfr x0,a a1,x:(r2)+
    abs a
    move x:(r3+$1e),b
    sub a,b
    move b,x1               ;       1 - |u|
    mpy x1,x0,a
    asl #$2,a,a
    abs a a,x0              ;       s = 4 u (1 - |u|)
    tfr x0,b a,x1
    mpy x1,x0,a             ;       s|s|
    sub b,a
    move a,x1
    mpy y1,x1,a             ;       0.225 (s|s| - s)
    add x0,a
    asr a
    tfr a,b
    add y0,b
    move x:(r2)+,x1
    move x:(r2),a b,y0      ;       half of the second and third together
    add x1,a                ;       phase += inc (wraps in a1)
    move a1,x0              ;       u, the signed phase
    tfr x0,a a1,x:(r2)+
    abs a
    move x:(r3+$1e),b
    sub a,b
    move b,x1               ;       1 - |u|
    mpy x1,x0,a
    asl #$2,a,a
    abs a a,x0              ;       s = 4 u (1 - |u|)
    tfr x0,b a,x1
    mpy x1,x0,a             ;       s|s|
    sub b,a
    move a,x1
    mpy y1,x1,a             ;       0.225 (s|s| - s)
    add x0,a
    asr a
    tfr a,b
    move b,x0               ;       half of the first
; --- the mix: w0 v0 + w1 (v1 + v2), by the halves, clipped (Braids' CLIP), times Level
mix:
    move x:(r2)+,y1
    mpy x0,y1,a x:(r2)+,x1
    mac x1,y0,a
    asl a                   ;       up to +-1.75 in the 56-bit a
    move x:(r2)+,y1
    move a,x0               ;       clipped to +-1
    mpy x0,y1,a
    asr #$2,a,a             ;       an oscillator's level: a quarter of the word
    tfr a,b r3,a
    move x:(r3+$d),x0
    add x0,a
    move a1,r3
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
