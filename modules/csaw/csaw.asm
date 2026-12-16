; CSaw (G1-Mods, frame8's variant 16): the "ugly saw", after Braids' CSAW (Mutable Instruments, MIT).
;   inputs 0 Master, 1 Width CV, 2 Notch CV        output 0 Out
;   parameters 0 Pitch, 1 Fine, 2 Width, 3 Notch, 4 Level, 5 Clean
; Audio rate. A slave oscillator: Master brings the master's increment (a MasterOsc's; E4's,
; 329.6 Hz, when nothing is plugged in), Pitch and Fine are a ratio to it (their routines send
; 2^((v - 64) / 12) as 8.16 and 2^((v - 64) / 1200) / 2, so the code only multiplies).
; A sawtooth whose first samples of each period are held at a level: 3 + 60 w samples (w = Width
; + 4 * its CV, 0..1; never more than a quarter of the period), held at -s (s = Notch + 4 * its
; CV, 0..1). Then an overdrive: x = 1.5 saw + s / 4, out = 2 x (0.75 - x^2 / 4), times Level, at
; an oscillator's level (a quarter of the word).
; Clean: the two steps of each period (the wrap, +1/2 down to -s, and the notch's end, -s up to
; the saw) are rounded with a polyBLEP: within one sample of a step, at the phase distance e
; from it, the saw gets Clean K (1 - e / inc)^2, K = half the step, minus after it and plus
; before. At 0 the steps are as they are, with their aliasing.
; The phase u is the whole word, one period -1..1, wrapping by itself; the saw is u / 2.
; A module costs what its dearest sample costs, so what does not change with the sample is three
; turns, one a sample (each 32,000 times a second): 0 the increment and the notch's end; 1 s,
; -s, s / 4 and the two steps' K with Clean in them; 2 the increment as a shift that makes it
; 1/2 .. 1 and a quarter over that (a sample next to a step multiplies by it where it
; divided), and the increment and the notch's end taken with them. Level's routine sends a
; quarter of Level.
; X data (31 words):
; [0] this sample's turn, as its distance from the jump, [1] the increment to come,
; [2] the notch's end to come, [3] the wrap's step, halved, times Clean,
; [4] the shift that makes the increment 1/2 .. 1, [5] a quarter over the increment so shifted,
; [6] 1/4, [7] the words of this data, [8] turn 0: the next turn's distance,,
; [9] Pitch's ratio (8.16),, [10] Fine's, halved,, [11] Width,, [12] 60/64,, [13] 3/64,,
; [14] 1/2: a quarter of the period, [15] turn 1: the next turn's distance,, [16] Notch,,
; [17] 1/4,, [18] Clean,, [19] 1, [20] turn 2: the next turn's distance,, [21] 1/4,
; [22] the sample's stream: the increment,, [23] the phase,, [24] -1 (so that u + 1 is exact),,
; [25] the notch's end as a phase,, [26] -s, the level held in the notch,,
; [27] the step at the notch's end, halved, times Clean, [28] the overdrive's stream: s / 4,,
; [29] 0.75,, [30] Level, a quarter.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 162 -> 151 cycles on the chip's dearest way (132 ->
; 130 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,x0            ; @in0  x0 = the master's increment
    move x:(r3),r1     ;       the turn's word, the way to its code: straight into r1
jumpt:
    bra r1                  ;       @to t0 t1 t2
; === turn 0: the increment; the notch's end, inc (3 + 60 w), w = Width + 4 CV in 0..1, at most a quarter of the period
t0:
    lua (r3+$8),r2
    move x:$0,y1            ; @in1  y1 = Width CV
    move x:(r2)+,x1
    move x1,x:(r3)
    move x:(r2)+,y0
    mpy y0,x0,a x:(r2)+,y0
    asl #$6,a,a
    tfr y1,b x:(r2)+,x1
    move a,x0
    mpy y0,x0,a
    asl a
    asl #$2,b,b
    tst b a,x0              ;       inc
    clr b iflt              ;       below 0: 0
    add x1,b
    move x:(r2)+,x1 b,y1    ;       w, held to 1 by the move
    mpy y1,x1,a x:(r2)+,x1
    add x1,a                ;       (3 + 60 w) / 64
    move x0,x:(r3+$1)
    move a,y1
    mpy x0,y1,a x:(r2)+,x1
    asl #$6,a,a
    cmp x1,a
    tfr x1,a ifgt
    move a,x:(r3+$2)
    bra join
; === turn 1: s = Notch + 4 CV in 0..1; -s, s / 4; the two steps' K, times Clean: the wrap's (s + 1/2) / 2, the
;     notch's end's (1 - the end) / 4 - s / 2
t1:
    lua (r3+$f),r2
    move x:$0,y0            ; @in2  y0 = Notch CV
    move x:(r2)+,x1
    move x1,x:(r3)
    tfr y0,b x:(r2)+,x1
    asl #$2,b,b
    tst b
    clr b iflt              ;       below 0: 0
    add x1,b
    move b,y1               ;       s, held to 1 by the move
    tfr y1,a
    neg a
    tfr y1,b
    asr b
    move a,x:(r3+$1a)
    tfr y1,a
    asr #$2,a,a
    move b,x1               ;       s / 2
    move a,x:(r3+$1c)
    move x:(r2)+,a
    add x1,a
    move x:(r2)+,y1
    move a,y0
    mpy y1,y0,a x:(r2)+,b
    move x:(r3+$2),y0
    sub y0,b
    asr #$2,b,b
    sub x1,b
    move a,x:(r3+$3)
    move b,y0
    mpy y1,y0,a
    move a,x:(r3+$1b)
    bra join
; === turn 2: the increment as a shift (made 1/2 .. 1) and a quarter over that; the increment and the notch's end
;     are taken with them
t2:
    lua (r3+$14),r2
    move x:(r3+$1),y0
    tfr y0,a
    move x:(r2)+,x1
    clb a,b
    normf b1,a              ;       1/2 .. 1
    move x1,x:(r3)
    move a,x0
    move x:(r2)+,a
    andi #$fe,ccr
    rep #<$c                ;       rep #12
    div x0,a                ;       12 bits in a0 (the first is the sign's)
    move b1,x:(r3+$4)
    move a0,a
    lsl #$c,a               ;       a1 = the quotient, 1/4 .. 1/2
    move y0,x:(r3+$16)
    move a1,x:(r3+$5)
    move x:(r3+$2),x1
    move x1,x:(r3+$19)
; === the sample: the phase; the saw u / 2, held at -s while u is before the notch's end; which step it is next to
join:
    lua (r3+$16),r2
    move x:(r2)+,y0
    move x:(r2),a
    add y0,a
    move a1,x0              ;       x0 = u, wrapped
    tfr x0,b x0,x:(r2)+
    asr b                   ;       the saw
    tfr x0,a x:(r2)+,y1
    sub y1,a x:(r2)+,x1      ;       e = u + 1: just after the wrap when below inc
    cmp y0,a
    blt after
    sub x1,a x:(r2)+,x1       ;       u + 1 - the notch's end: negative inside the notch
    tfr x1,b iflt
    move x:(r2)+,x1           ;       (a move leaves the flags)
    bge nafter
    neg a                   ;       before the notch's end
    cmp y0,a
    blt minus
    bra drive
nafter:
    cmp y0,a
    blt plus                ;       just after the notch's end
    tfr x0,a
    add y1,a
    neg a                   ;       1 - u: just before the wrap when below inc
    cmp y0,a
    bge drive               ;       not within a sample of a step
    move x:(r3+$3),x1
minus:
    move x:(r3+$4),y1
    normf y1,a              ;       e by the increment's shift,
    move x:(r3+$5),y1
    move a,x0
    move x:(r3+$6),a
    mac -x0,y1,a            ;       1/4 less it times a quarter over the increment so shifted:
    asl #$2,a,a             ;       1 - e / inc
    move a,x0
    mpy x0,x0,a
    move a,x0
    mpy x1,x0,a             ;       K (1 - e / inc)^2, Clean in it
    sub a,b                 ;       before a step: the other way
    bra drive
after:
    move x:(r3+$1a),b             ;       in the notch
    move x:(r3+$3),x1
plus:
    move x:(r3+$4),y1
    normf y1,a              ;       e by the increment's shift,
    move x:(r3+$5),y1
    move a,x0
    move x:(r3+$6),a
    mac -x0,y1,a            ;       1/4 less it times a quarter over the increment so shifted:
    asl #$2,a,a             ;       1 - e / inc
    move a,x0
    mpy x0,x0,a
    move a,x0
    mpy x1,x0,a             ;       K (1 - e / inc)^2, Clean in it
    add a,b                 ;       the saw, rounded
; === the overdrive: x = 1.5 saw + s / 4, out = 2 x (0.75 - x^2 / 4); Level
drive:
    lua (r3+$1c),r2
    move b,x0
    tfr b,a x:(r2)+,x1
    asr a
    add x0,a                ;       1.5 saw
    add x1,a
    move a,x0               ;       x, held to -1..1
    mpy x0,x0,a x:(r2)+,b
    asr #$2,a,a
    sub a,b
    move b,y1
    mpy x0,y1,a x:(r2)+,y1
    asl a
    move a,x0
    mpy x0,y1,b r3,a        ;       Out: an oscillator's level, a quarter of the word
    move x:(r3+$7),x0
    add x0,a
    move a1,r3
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
