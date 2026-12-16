; Byte (G1-Mods, frame8's variant 18): bytebeat. A counter t and one of sixteen one-line formulas,
; the low 8 bits of the result held between steps and centred: out = ((v & 255) - 128) / 128.
;   inputs 0 CV, 1 Reset, 2 Master        output 0 Out
;   parameters 0 Formula, 1 Rate, 2 A, 3 B
; Audio rate. Master is the metronome: t advances at the master's pitch times 2^Rate (Rate 0..7
; octaves), so a MasterOsc transposes the beat with the keyboard. With nothing plugged in a
; master input reads E4 (329.6 Hz, whatever the note), so t runs at 330 Hz times 2^Rate; a
; master under 6 Hz counts as none and t runs at 8 kHz times 2^Rate. CV adds to A (4 * CV * 128, held to 0 and up; A is 7 bits). A rising
; edge at Reset (above 0.1, armed again below 0.05) starts t at 0 again.
; The formulas (t is 24 bits; A the constant, B a shift 0..15; the classics are viznut's, 2011):
;    0  t & (t >> B)                                  1  t * (A & t >> B)
;    2  (t*5 & t >> B) | (t*3 & t >> (B+3))           3  t * ((t >> (B+4) | t >> B) & A & t >> 4)
;    4  (t >> B | t | t >> ((t >> 16) & 15)) * A + (t >> 11 & 7)
;    5  t * (A & t >> B) | t >> 3                     6  (t >> B ^ t >> (B+2)) * A
;    7  t ^ (t >> B) * A                              8  t * A >> B
;    9  (t * A) ^ (t >> B)                           10  t * (A | t >> B)
;   11  (t >> B) * A | t                             12  t * t >> B
;   13  t * (A & 15) & (t >> B)                      14  t ^ (t * A >> B)
;   15  (t & A) * (t >> B)
; X data (19 words): [0] Formula 0..15, [1] Rate 0..7, [2] A 0..127, [3] B 0..15 (whole numbers,
; written by their routines), [4] t, [5] its fraction, [6] the value held, [7] Reset has fired
; (not armed), [8] A with the CV, [9] and [10] words to use, [11] $7F, [12] $FF, [13] $80,
; [14] 0.1, [15] 0.05, [16] $400 (the slowest master, 6 Hz), [17] $155555 (8 kHz), [18] 19.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it. A product (mpyuu) sits one bit up, the fractions' way: asr, then its low word.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 177 -> 164 cycles on the chip's dearest way (162 ->
; 157 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,y1            ; @in0  y1 = CV
    move y1,b
    asl #$2,b,b
    tst b
    clr b iflt              ;       below 0: 0
    move x:(r3+$2),x1       ;       A
    move b1,a
    lsr #$10,a              ;       4 CV as 0..127 (and on)
    add x1,a
    move x:(r3+$b),x1
    and x1,a                ;       7 bits
    move x:$0,y0            ; @in1  y0 = Reset
; --- Reset: a rising edge starts t again
    move a1,x:(r3+$8)
    tfr y0,a
    move x:(r3+$e),x1       ;       0.1
    cmp x1,a
    ble low
    move x:(r3+$7),b        ;       fired already?
    tst b
    bne armed
    move x:(r3+$b),x1
    clr b
    move x1,x:(r3+$7)       ;       fired
    move b,x:(r3+$4)        ;       t = 0
    move b,x:(r3+$5)
    bra armed
low:
    move x:(r3+$f),x1       ;       0.05
    cmp x1,a
    bgt armed
    clr b
    move b,x:(r3+$7)        ;       armed again
armed:
; --- the clock: t and its fraction, 48 bits, go on by the master's increment times 2^Rate
    move x:$0,x0            ; @in2  x0 = the master's increment, four times
    tfr x0,a
    asr a                   ;       the master's pitch in steps of t a sample
    move x:(r3+$10),x1
    cmp x1,a
    bgt clock
    move x:(r3+$11),a       ;       no master: 8 kHz
clock:
    move x:(r3+$1),x0       ;       Rate
    clr b a,x1
    clr a x1,b0             ;       b = the step, whole : fraction as the counter
    move x:(r3+$4),a1
    move x:(r3+$5),a0
    asl x0,b,b
    add b,a a1,x0           ;       x0 = t as it was
    move a1,x:(r3+$4)
    move a0,x:(r3+$5)
    move a1,b
    sub x0,b
    beq hold                ;       t has not moved: the value held
    move a1,x0              ;       x0 = t
    move x:(r3+$8),y0       ;       y0 = A
    move x:(r3+$3),y1       ;       y1 = B
    move x:(r3),b           ;       Formula: four compares to any of the sixteen
    cmp #<$8,b
    bge d8
    cmp #<$4,b
    bge d4
    cmp #<$2,b
    bge d2
    cmp #<$1,b
    beq f1
    bra f0
d2:
    cmp #<$3,b
    beq f3
    bra f2
d4:
    cmp #<$6,b
    bge d6
    cmp #<$5,b
    beq f5
    bra f4
d6:
    cmp #<$7,b
    beq f7
    bra f6
d8:
    cmp #<$c,b
    bge d12
    cmp #<$a,b
    bge d10
    cmp #<$9,b
    beq f9
    bra f8
d10:
    cmp #<$b,b
    beq f11
    bra f10
d12:
    cmp #<$e,b
    bge d14
    cmp #<$d,b
    beq f13
    bra f12
d14:
    cmp #<$f,b
    beq f15
    bra f14
f0:
    move x0,a               ;       t & (t >> B)
    lsr y1,a
    and x0,a
    bra value
f1:
    move x0,a               ;       t * (A & t >> B)
    lsr y1,a
    and y0,a
    move a1,x1
    mpyuu x0,x1,b
    asr b
    move b0,x1
    move x1,a
    bra value
f2:
    move x0,a               ;       (t*5 & t >> B) | (t*3 & t >> (B+3))
    lsl #$2,a
    add x0,a y1,b
    add #<$3,b
    move a1,x1              ;       t*5
    move x0,a
    lsr y1,a
    and x1,a
    move b1,x1
    move a1,x:(r3+$9)
    move x0,a
    lsr x1,a
    move a1,x:(r3+$a)       ;       t >> (B+3)
    move x0,a
    lsl #$1,a
    add x0,a                ;       t*3
    move x:(r3+$a),x1
    and x1,a
    move x:(r3+$9),x1
    or x1,a
    bra value
f3:
    move y1,b               ;       t * ((t >> (B+4) | t >> B) & A & t >> 4)
    add #<$4,b
    move x0,a
    move b1,x1
    lsr x1,a
    move a1,x:(r3+$9)
    move x0,a
    lsr y1,a
    move x:(r3+$9),x1
    or x1,a
    and y0,a
    move a1,x:(r3+$9)
    move x0,a
    lsr #$4,a
    move x:(r3+$9),x1
    and x1,a
    move a1,x1
    mpyuu x0,x1,b
    asr b
    move b0,x1
    move x1,a
    bra value
f4:
    move x0,a               ;       (t >> B | t | t >> ((t >> 16) & 15)) * A + (t >> 11 & 7)
    lsr #$10,a
    and #<$f,a
    move a1,x1
    move x0,a
    lsr x1,a
    move a1,x:(r3+$9)
    move x0,a
    lsr y1,a
    or x0,a
    move x:(r3+$9),x1
    or x1,a
    move a1,x1
    mpyuu x1,y0,b
    asr b x0,a
    lsr #$b,a
    move b0,x1
    and #<$7,a
    add x1,a
    bra value
f5:
    move x0,a               ;       t * (A & t >> B) | t >> 3
    lsr y1,a
    and y0,a
    move a1,x1
    mpyuu x0,x1,b
    asr b x0,a
    lsr #$3,a
    move b0,x1
    or x1,a
    bra value
f6:
    move y1,b               ;       (t >> B ^ t >> (B+2)) * A
    add #<$2,b
    move x0,a
    move b1,x1
    lsr x1,a
    move a1,x:(r3+$9)
    move x0,a
    lsr y1,a
    move x:(r3+$9),x1
    eor x1,a
    move a1,x1
    mpyuu x1,y0,b
    asr b
    move b0,x1
    move x1,a
    bra value
f7:
    move x0,a               ;       t ^ (t >> B) * A
    lsr y1,a
    move a1,x1
    mpyuu x1,y0,b
    asr b x0,a
    move b0,x1
    eor x1,a
    bra value
f8:
    mpyuu x0,y0,b           ;       t * A >> B
    asr b
    move b0,x1
    move x1,a
    lsr y1,a
    bra value
f9:
    mpyuu x0,y0,b           ;       (t * A) ^ (t >> B)
    asr b x0,a
    move b0,x1
    lsr y1,a
    eor x1,a
    bra value
f10:
    move x0,a               ;       t * (A | t >> B)
    lsr y1,a
    or y0,a
    move a1,x1
    mpyuu x0,x1,b
    asr b
    move b0,x1
    move x1,a
    bra value
f11:
    move x0,a               ;       (t >> B) * A | t
    lsr y1,a
    move a1,x1
    mpyuu x1,y0,b
    asr b
    move b0,x1
    move x1,a
    or x0,a
    bra value
f12:
    move x0,x1              ;       t * t >> B
    mpyuu x0,x1,b
    asr b
    move b0,x1
    move x1,a
    lsr y1,a
    bra value
f13:
    move y0,a               ;       t * (A & 15) & (t >> B)
    and #<$f,a
    move a1,x1
    mpyuu x0,x1,b
    asr b x0,a
    move b0,x1
    lsr y1,a
    and x1,a
    bra value
f14:
    mpyuu x0,y0,b           ;       t ^ (t * A >> B)
    asr b
    move b0,x1
    move x1,a
    lsr y1,a
    move a1,x1
    move x0,a
    eor x1,a
    bra value
f15:
    move x0,a               ;       (t & A) * (t >> B)
    and y0,a
    move a1,x1
    move x0,a
    lsr y1,a
    move a1,x0
    mpyuu x0,x1,b
    asr b
    move b0,x1
    move x1,a
value:
    move x:(r3+$c),x1
    and x1,a                ;       v & 255
    move x:(r3+$d),x1
    sub x1,a                ;       - 128
    lsl #$10,a              ;       -1..1
    move a1,x:(r3+$6)       ;       held
    move a1,x0
    move x0,a               ;       a alone (a product's top byte would make the output saturate)
    bra out
hold:
    move x:(r3+$6),a
out:
    asr #$2,a,a             ;       an oscillator's level: a quarter of the word
    tfr a,b r3,a
    move x:(r3+$12),x0
    add x0,a
    move a1,r3              ;       r3 -> past the data
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
