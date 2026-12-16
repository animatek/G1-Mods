; ChipArp (G1-Mods, frame8's variant 33): the C64 arpeggio as a module, a chord stepped faster than a
; note is played. From NM 3.03 Dirty (its type 60), written again for this dialect.
;   inputs 0 Clk, 1 Rst, 2 Note 2 CV, 3 Note 3 CV      outputs 0 Pitch, 1 Trig
;   parameters 0 Rate, 1 Steps (2-4), 2-5 Note 1-4 (64 = the note itself), 6 Oct (1-3)
; Control rate: a tick is 1/24000 s. Notes 1 to Steps are played in turn, then again an octave up, Oct
; octaves in all. Without a clock Rate is frames a second (50: a PAL frame, the sound of a SID; 0 holds).
; With a clock every edge steps and Rate is steps a clock, Rate / 16 + 1, spread over the clock's period
; as it was last measured; the clock is there from its first edge until 2 s pass without one. Rst goes
; back to note 1 (a clock edge on the same tick is taken by it). Pitch is in semitones ($8000 each); the
; CV inputs add to notes 2 and 3 while they sound. Trig is high for the first half of a step (the clock
; itself until its period is known). Four LEDs: the chord's note.
; X data (28 words): [0] KTH, [1] KHALF, [2] KHI, [3] K12, [4] KONE, [5] K2S, [6] K350, [7] RATE,
;   [8] STEPS, [9] N1, [10] N2, [11] N3, [12] N4, [13] OCTLIM, [14] PCLK, [15] PRST, [16] PH, [17] REM,
;   [18] OCTW, [19] LEDW, [20] TPER, [21] TCNT, [22] ACC, [23] SUB, [24] EDGE, [25] RSTF, [26] CV2,
;   [27] CV3.
; The parameters' words are written by their routines (build.py): Steps as v + 2, a note as (v - 64)
; semitones, Oct as (v + 1) octaves; Rate as it is.
; r3 stays at the data's start; y0 is the threshold and y1 the logic high from the top to the end, but
; y0 where the frame's step is worked out. Word 0 runs in the previous module's nop slot (no a or b); no
; branch lands on the nop slot or after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 244 -> 234 cycles on the chip's dearest way (231 ->
; 229 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,x0            ; @in0  x0 = Clk
    move x:$0,x1            ; @in1  x1 = Rst
    move x:$0,y0            ; @in2
    move y0,x:(r3+$1a)
    move x:$0,y0            ; @in3
    move y0,x:(r3+$1b)
    move x:(r3+$2),y1           ;       y1 = high
; Rst: a rising edge goes back to note 1
    clr b x:(r3),y0         ;       y0 = the threshold
    tfr x1,a
    cmp y0,a
    tfr y1,b ifgt           ;       b = Rst now, high or 0
    move x:(r3+$f),a
    move b1,x:(r3+$f)
    sub a,b
    ble clk                 ;       no rising edge
    clr a
    move y1,x:(r3+$19)
    move a1,x:(r3+$11)
    move a1,x:(r3+$12)
    move a1,x:(r3+$10)
    move a1,x:(r3+$16)
; Clk: its edge, and its period in ticks
clk:
    clr b
    tfr x0,a
    cmp y0,a
    tfr y1,b ifgt           ;       b = Clk now
    move x:(r3+$e),a
    move b1,x:(r3+$e)
    sub a,b
    move x:(r3+$15),a
    move b1,x:(r3+$18)
    tst a
    beq cnt                 ;       not counting
    add #<$1,a
    move x:(r3+$5),x1
    cmp x1,a
    bgt gone
    move a1,x:(r3+$15)
    bra cnt
gone:
    clr a                   ;       2 s without an edge: no clock
    move a1,x:(r3+$15)
    move a1,x:(r3+$14)
cnt:
    move x:(r3+$18),a
    tst a
    ble noedge
    move x:(r3+$15),a           ;       an edge: the period is the ticks since the last one
    tst a
    beq first
    move a1,x:(r3+$14)
first:
    clr a                   ;       and everything starts again from it
    move a1,x:(r3+$16)
    move a1,x:(r3+$17)
    move a1,x:(r3+$10)
    add #<$1,a
    move a1,x:(r3+$15)
; does this tick step? Rst's tick: no. An edge: yes. A known period: its sub-steps. Else the frames.
noedge:
    move x:(r3+$19),a
    tst a
    beq edge
    clr a
    move a1,x:(r3+$19)
    bra outs
edge:
    move x:(r3+$18),a
    tst a
    bgt step
    move x:(r3+$14),a
    tst a
    beq rate
    move a1,x0              ;       x0 = the period
    move x:(r3+$7),b
    lsr #$4,b
    add #<$1,b
    move x:(r3+$16),a
    move b1,x1              ;       x1 = steps a clock, 1..8
    add x1,a
    cmp x0,a
    blt hold
    move x:(r3+$17),b
    add #<$1,b
    cmp x1,b
    bge hold                ;       the last sub-step is the next edge's
    sub x0,a
    move b1,x:(r3+$17)
    move a1,x:(r3+$16)
    bra step
hold:
    move a1,x:(r3+$16)
    bra outs
rate:
    move x:(r3+$7),a
    tst a
    beq outs                ;       Rate 0 holds
    move a1,x0
    move x:(r3+$6),y0
    mpy y0,x0,a             ;       a0 = 2 * Rate * 350
    asr a
    move x:(r3),y0           ;       y0 = the threshold again
    move a0,x1              ;       x1 = the accumulator's step
    move x:(r3+$10),a
    add x1,a
    move x:(r3+$4),x1
    tfr a,b
    and x1,b
    lsr #$17,a
    move b1,x:(r3+$10)            ;       23 bits of it
    tst a
    beq outs                ;       no frame ended
; a step: the next note of the chord; past the last, note 1 an octave up; past the last octave, the first
step:
    move x:(r3+$11),a
    add #<$1,a
    move x:(r3+$8),x1
    cmp x1,a
    blt same
    move x:(r3+$12),b
    move x:(r3+$3),x0
    add x0,b
    move x:(r3+$d),x0
    cmp x0,b
    clr b ifge
    clr a
    move b1,x:(r3+$12)
same:
    move a1,x:(r3+$11)
; every tick: the pitch, the LEDs, the trig
outs:
    move x:(r3+$11),a
    move x:(r3+$9),b
    cmp #<$1,a
    move x:(r3+$a),x0
    tfr x0,b ifeq
    move x:(r3+$1a),x0
    add x0,b ifeq           ;       note 2 and its CV
    cmp #<$2,a
    move x:(r3+$b),x0
    tfr x0,b ifeq
    move x:(r3+$1b),x0
    add x0,b ifeq           ;       note 3 and its CV
    cmp #<$3,a
    move x:(r3+$c),x0
    tfr x0,b ifeq
    move x:(r3+$12),x0
    add x0,b
    move a1,x0
    clr b b,x:$0            ; @out0  Pitch
    add #<$1,b
    asl x0,b,b              ;       bit REM
    move x:(r3+$14),a
    move b1,x:(r3+$13)
    clr b                   ;       b = the trig
    tst a
    beq hz
    asr a
    move a1,x1              ;       half the period
    move x:(r3+$16),a
    cmp x1,a
    tfr y1,b iflt           ;       the first half of a clock's sub-step
    bra gout
hz:
    move x:(r3+$7),a
    tst a
    beq ext
    move x:(r3+$10),a
    move x:(r3+$1),x1
    cmp x1,a
    tfr y1,b iflt           ;       the first half of a frame
    bra gout
ext:
    move x:(r3+$e),a           ;       held: the clock itself
    tst a
    tfr y1,b ifne
gout:
    lua (r3+$1c),r3      ;       r3 -> past the data
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out1 Trig
