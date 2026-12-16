; Op4 (G1-Mods, frame40's variant 2): a voice of four operators, frequency modulation as the
; keyboards of the eighties made it: sines that move each other's phase, each with a ratio to the
; note, a level and an envelope of its own, wired by one of eight algorithms. Written new for
; this DSP; no code of anybody's.
;   inputs 0 Master, 1 Gate, 2 Vel, 3 Bright, 4..7 In 1..4 (into an operator's phase)
;   outputs 0 Out, 1 Out 3 (operator 3 alone, at an oscillator's level)
;   parameters, nine an operator (1, 2, 3, 4): Ratio, Fine, Detune, Level, Attack, Decay,
;              Sustain, Release, Velocity; then Algorithm, Feedback, Bright, Level
; An operator is a phase, what the others and its input add to it, the sine of that as a parabola
; set right (q = p (1 - |p|), then q (0.7734 + 0.8984 |q|), a quarter of the word at full level) by
; its level now, which its envelope's job writes as the two words the sine's two parts take. A
; full operator moves another's phase two cycles each way (4 pi), as its input does at an
; oscillator's level. Operator 4 feeds itself: Feedback by the mean of its last outputs.
; Two turns take the samples in twos, so an operator is worked out 48,000 times a second:
;   A  operators 4 and 3, and one operator's envelope (each 12,000 times a second)
;   B  operators 2 and 1, the output (held for two samples), and one of twelve other jobs (each
;      4,000 times a second): the gate and the velocity; Bright on the six ways of the algorithm;
;      each operator's step from Master by its Fine, Detune and Ratio; each operator's Level by
;      the velocity
; An envelope: a new key sends it up by Attack's step (kept below 0 while it rises, as its level
; less 1), at the top it falls to Sustain by Decay's part of the way left, the key's release
; sends it to 0 by Release's. Its level by Level and by 1 - Velocity (1 - the velocity) is the
; operator's.
; X data (105 words):
; [0] whose turn it is, [1] operator 4: its step,, [2] its phase,, [3] Feedback,
; [4] what its level takes of the sine's square part,, [5] and of its straight part,,
; [6] operator 4's output,, [7] and the mean the feedback takes,
; [8] its level in the output (Algorithm), [9] operator 3: its step,, [10] its phase,,
; [11] 4 into 3, by Bright (the six ways of Algorithm, by Bright),
; [12] what its level takes of the sine's square part,, [13] and of its straight part,,
; [14] operator 3's output, [15] its level in the output (Algorithm),
; [16] turn A's part of the output, [17] operator 2: its step,, [18] its phase,, [19] 3 into 2,
; [20] 4 into 2, [21] what its level takes of the sine's square part,,
; [22] and of its straight part,, [23] its level in the output (Algorithm),
; [24] operator 1: its step,, [25] its phase,, [26] 2 into 1, [27] 3 into 1, [28] 4 into 1,
; [29] what its level takes of the sine's square part,, [30] and of its straight part,,
; [31] its level in the output (Algorithm), [32] Level, [33] the output, held,
; [34] the next envelope's words, as their number, [35] the next other job, as its distance,
; [36] the gate: 0 or 1, [37] -1 for a while after a new key, [38] -1 while the key is up,
; [39] 1 less the velocity, [40] Bright, [41] Bright and its input, 0..1,
; [42] the words of all this data, [43] Algorithm's 3 into 4, [44] Algorithm's 2 into 3,
; [45] Algorithm's 2 into 4, [46] Algorithm's 1 into 2, [47] Algorithm's 1 into 3,
; [48] Algorithm's 1 into 4, [49] Attack's step,, [50] Decay's part,, [51] Sustain,,
; [52] Release's part,, [53] the envelope (below 0: rising, as its level less 1),,
; [54] operator 4: Level,, [55] Velocity,,
; [56] Level by the velocity, for the sine's square part,, [57] and for its straight part,,
; [58] where its two levels are,, [59] where the next envelope's words are, [60] Attack's step,,
; [61] Decay's part,, [62] Sustain,, [63] Release's part,,
; [64] the envelope (below 0: rising, as its level less 1),, [65] operator 3: Level,,
; [66] Velocity,, [67] Level by the velocity, for the sine's square part,,
; [68] and for its straight part,, [69] where its two levels are,,
; [70] where the next envelope's words are, [71] Attack's step,, [72] Decay's part,,
; [73] Sustain,, [74] Release's part,, [75] the envelope (below 0: rising, as its level less 1),,
; [76] operator 2: Level,, [77] Velocity,,
; [78] Level by the velocity, for the sine's square part,, [79] and for its straight part,,
; [80] where its two levels are,, [81] where the next envelope's words are, [82] Attack's step,,
; [83] Decay's part,, [84] Sustain,, [85] Release's part,,
; [86] the envelope (below 0: rising, as its level less 1),, [87] operator 1: Level,,
; [88] Velocity,, [89] Level by the velocity, for the sine's square part,,
; [90] and for its straight part,, [91] where its two levels are,,
; [92] where the next envelope's words are, [93] operator 4: Fine's ratio, halved,,
; [94] Detune's, halved,, [95] Ratio / 32, [96] operator 3: Fine's ratio, halved,,
; [97] Detune's, halved,, [98] Ratio / 32, [99] operator 2: Fine's ratio, halved,,
; [100] Detune's, halved,, [101] Ratio / 32, [102] operator 1: Fine's ratio, halved,,
; [103] Detune's, halved,, [104] Ratio / 32.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 167 -> 151 cycles on the chip's dearest way (133 ->
; 125 as G1-Emu counts). A comment's part about a word that moved may stand a line off. The distance to the next
; turn's code, which was a number, is written as its labels, #(there-here): the assembler counts it.

    move x:(r3),x0            ;       whose turn it was: 0, or all ones
    tfr x0,a
    not a
    move a1,x:(r3)
    bpl turnb
; === A: operators 4 and 3, an envelope
    lua (r3+$1),r2
    move x:(r3+$7),y0            ;       its own output, the mean of the last ones
    move x:(r2)+,x0         ;       operator 4
    move x:(r2),a
    add x0,a
    move a1,x:(r2)+
    move x:(r2)+,y1
    mpy y1,y0,a a1,x1       ;       its phase, -1..1 a cycle, wrapped
    move x:$0,y0            ; @in7  In 4
    add y0,a
    asl #$4,a,a             ;       a full operator moves the phase two cycles each way
    add x1,a
    move a1,x1              ;       p
    tfr x1,a
    abs a x:(r2)+,y1
    tfr x1,a a,y0
    mac -x1,y0,a            ;       q = p (1 - |p|): a quarter of the parabola
    abs a a,x0
    move a,y0
    mpy y1,y0,a x:(r2)+,y1
    add y1,a                ;       its level by (0.7734 + 0.8984 |q|): the parabola made a sine, a quarter of the word
    move a,y0
    mpy y0,x0,a
    move a,x:(r2)+ a,y0
    move x:(r2),b
    add y0,b
    asr b
    move b,x:(r2)+
    move x:(r2)+,y1
    mpy y1,y0,b x:(r2)+,x0  ;       the output's sum; operator 3
    move x:(r2),a
    add x0,a
    move a1,x:(r2)+
    move x:(r2)+,y1
    mpy y1,y0,a a1,x1       ;       its phase, -1..1 a cycle, wrapped
    move x:$0,y0            ; @in6  In 3
    add y0,a
    asl #$4,a,a             ;       a full operator moves the phase two cycles each way
    add x1,a
    move a1,x1              ;       p
    tfr x1,a
    abs a x:(r2)+,y1
    tfr x1,a a,y0
    mac -x1,y0,a            ;       q = p (1 - |p|): a quarter of the parabola
    abs a a,x0
    move a,y0
    mpy y1,y0,a x:(r2)+,y1
    add y1,a                ;       its level by (0.7734 + 0.8984 |q|): the parabola made a sine, a quarter of the word
    move a,y0
    mpy y0,x0,a
    move a,x:(r2)+ a,y0
    move x:(r2)+,y1
    mac y1,y0,b r3,a
; --- an envelope: r2 to its words
    move x:(r3+$22),x0
    add x0,a b,x:(r2)+
    move y0,x:$0            ; @out1 Out 3: operator 3 alone (the word keeps it till the next turn A)
    move a1,r2
    move x:(r3+$25),b
    move x:(r2)+,x0
    move x:(r2)+,x1
    move x:(r2)+,y0
    move x:(r2)+,y1
    move x:(r2),a
    add a,b
    tst a
    tpl b,a                 ;       a new key: it rises from where it is
    tst a
    bpl e3
    move x:(r3+$26),b
    tst b
    bne e2
    add x0,a #$7f,b         ;       rising, by Attack's step,
    tpl b,a                 ;       to the top
    bra e4
e2:
    move #$80,b
    sub b,a                 ;       the key let go while it rose: its level, and down from the next time
    bra e4
e3:
    move x:(r3+$26),b
    tst b
    tfr x1,b
    tne y1,b
    tfr y0,b b,x1           ;       Decay's part of the way to Sustain, or with the key up
    clr b ifne
    sub a,b
    move b,y0
    mac x1,y0,a             ;       Release's of the way to 0
e4:
    move a,x:(r2)+
    asl a x:(r2)+,x1         ;       (past Level and Velocity, the levels' job's)
    lsr a x:(r2)+,x1         ;       its level, rising or not: the sign's bit off
    move x:(r2)+,x1
    move a1,y0
    mpy x1,y0,b x:(r2)+,x1
    move x:(r2)+,x0
    move r3,a
    add x0,a
    move a1,r1              ;       r1 to the operator's two levels
    mpy x1,y0,b b,x:(r1)+
    move b,x:(r1)
    move x:(r2)+,x0
    move x0,x:(r3+$22)
    bra join
; === B: operators 2 and 1, the output, another job
turnb:
    lua (r3+$11),r2
    move x:(r3+$e),y0
    move x:(r2)+,x0         ;       operator 2
    move x:(r2),a
    add x0,a
    move a1,x:(r2)+
    move x:(r2)+,y1
    mpy y1,y0,a a1,x1       ;       its phase, -1..1 a cycle, wrapped
    move x:(r3+$6),y0
    move x:(r2)+,y1
    mac y1,y0,a x:$0,y0     ; @in5  In 2
    add y0,a
    asl #$4,a,a             ;       a full operator moves the phase two cycles each way
    add x1,a
    move a1,x1              ;       p
    tfr x1,a
    abs a x:(r2)+,y1
    tfr x1,a a,y0
    mac -x1,y0,a            ;       q = p (1 - |p|): a quarter of the parabola
    abs a a,x0
    move a,y0
    mpy y1,y0,a x:(r2)+,y1
    add y1,a                ;       its level by (0.7734 + 0.8984 |q|): the parabola made a sine, a quarter of the word
    move a,y0
    mpy y0,x0,a x:(r2)+,y1
    move x:(r3+$10),b
    move x:(r2)+,x0 a,y0    ;       operator 1
    mac y1,y0,b x:(r2),a
    add x0,a
    move a1,x:(r2)+
    move x:(r2)+,y1
    mpy y1,y0,a a1,x1       ;       its phase, -1..1 a cycle, wrapped
    move x:(r3+$e),y0
    move x:(r2)+,y1
    mac y1,y0,a x:(r2)+,y1
    move x:(r3+$6),y0
    mac y1,y0,a x:$0,y0     ; @in4  In 1
    add y0,a
    asl #$4,a,a             ;       a full operator moves the phase two cycles each way
    add x1,a
    move a1,x1              ;       p
    tfr x1,a
    abs a x:(r2)+,y1
    tfr x1,a a,y0
    mac -x1,y0,a            ;       q = p (1 - |p|): a quarter of the parabola
    abs a a,x0
    move a,y0
    mpy y1,y0,a x:(r2)+,y1
    add y1,a                ;       its level by (0.7734 + 0.8984 |q|): the parabola made a sine, a quarter of the word
    move a,y0
    mpy y0,x0,a
    move x:(r2)+,y1
    move a,y0
    mac y1,y0,b
    move x:(r2)+,y1
    move b,x0
    mpy x0,y1,a
    move a,x:(r3+$21)
    move x:(r3+$23),a
    lsr #$10,a
    move a1,r2
jumpb:
    bra r2                  ;       @to gate inc4 inc3 inc2 inc1 vel bright ways lev4 lev3 lev2 lev1
; --- the gate: -1 in TRG after a new key (till this job comes again), -1 in OFF while it is up; the velocity
gate:
    clr b x:$0,a            ; @in1  Gate
    tst a #$7f,x0
    tgt x0,b
    move x:(r3+$24),a
    move b,x:(r3+$24)
    sub a,b #$80,x1
    move #$0,x0
    tfr x0,a
    tgt x1,a
    move x:(r3+$24),b
    move a,x:(r3+$25)
    tst b
    tfr x0,a
    teq x1,a
    move #(inc4-jumpb),x1 
    move a,x:(r3+$26)
    move x1,x:(r3+$23)
    bra join
; --- the velocity: what the key lacked of a full one; and a new key's phases
vel:
    move x:$0,a             ; @in2  Vel
    asl #$2,a,a
    move #$7f,b
    sub a,b
    clr b iflt
    move x:(r3+$25),a
    move b,x:(r3+$27)
    tst a
    beq v1
    clr a                   ;       a new key: the four phases from 0, so every note starts alike
    move a,x:(r3+$2)
    move a,x:(r3+$a)
    move a,x:(r3+$12)
    move a,x:(r3+$19)
v1:
    move #(bright-jumpb),x1 
    move x1,x:(r3+$23)
    bra join
; --- Bright, and what comes in at its input, on the algorithm's six ways
bright:
    move x:$0,a             ; @in3  Bright
    asl #$2,a,a
    move x:(r3+$28),x0
    add x0,a
    clr a iflt
    lua (r3+$2b),r2
    move a,x0
    move a,x:(r3+$29)
    move x:(r2)+,y1
    mpy x0,y1,b x:(r2)+,y1
    move #(ways-jumpb),x1 
    move b,x:(r3+$b)
    mpy x0,y1,b x:(r2)+,y1
    move x1,x:(r3+$23)
    move b,x:(r3+$13)
    mpy x0,y1,b
    move b,x:(r3+$14)
    bra join
ways:
    move x:(r3+$29),x0
    lua (r3+$2e),r2
    move #(lev4-jumpb),x1 
    move x1,x:(r3+$23)
    move x:(r2)+,y1
    mpy x0,y1,b x:(r2)+,y1
    move b,x:(r3+$1a)
    mpy x0,y1,b x:(r2)+,y1
    move b,x:(r3+$1b)
    mpy x0,y1,b
    move b,x:(r3+$1c)
    bra join
; --- an operator's level: Level, less Velocity's part of what the key lacked, for the sine's two parts
lev4:
    lua (r3+$36),r2
    move #(lev3-jumpb),x1 
    move x1,x:(r3+$23)
    bra levs
lev3:
    lua (r3+$3f),r2
    move #(lev2-jumpb),x1 
    move x1,x:(r3+$23)
    lua (r2+$2),r2
    bra levs
lev2:
    lua (r3+$3f),r2
    move #(lev1-jumpb),x1 
    move x1,x:(r3+$23)
    lua (r2+$d),r2
    bra levs
lev1:
    lua (r3+$3f),r2
    lua (r2+$18),r2
    move #(gate-jumpb),x1 
    move x1,x:(r3+$23)
levs:
    move x:(r2)+,x0
    move x:(r2)+,y1
    move x:(r3+$27),y0
    mpy y1,y0,b
    tfr x0,a b,y1
    mac -x0,y1,a
    move #$73,y1            ;       0.9: the sine's square part
    move a,x0
    mpy x0,y1,b
    move #$63,y1            ;       0.775: its straight part
    mpy x0,y1,b b,x:(r2)+
    move b,x:(r2)+
    bra join
; --- an operator's step: Master by Fine's, Detune's and Ratio's
inc4:
    lua (r3+$3f),r2
    lua (r3+$1),r1
    lua (r2+$1e),r2
    move #(inc3-jumpb),x1 
    move x1,x:(r3+$23)
    bra incs
inc3:
    lua (r3+$3f),r2
    lua (r3+$9),r1
    lua (r2+$21),r2
    move #(inc2-jumpb),x1 
    move x1,x:(r3+$23)
    bra incs
inc2:
    lua (r3+$3f),r2
    lua (r3+$11),r1
    lua (r2+$24),r2
    move #(inc1-jumpb),x1 
    move x1,x:(r3+$23)
    bra incs
inc1:
    lua (r3+$3f),r2
    lua (r3+$18),r1
    lua (r2+$27),r2
    move #(vel-jumpb),x1 
    move x1,x:(r3+$23)
incs:
    move x:$0,x0            ; @in0  Master: the master's step
    move x:(r2)+,y1
    mpy x0,y1,a
    asl a
    move x:(r2)+,y1
    move a,x0
    mpy x0,y1,a
    asl a
    move x:(r2)+,y1
    move a,x0
    mpy x0,y1,a
    asl #$5,a,a
    move a1,x:(r1)          ;       wrapped: a step past half the rate folds
join:
; --- every sample: the output, held
    move r3,a
    move x:(r3+$2a),x0
    add x0,a
    move x:(r3+$21),b
    move a1,r3
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
