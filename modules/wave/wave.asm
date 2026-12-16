; Wave (G1-Mods, frame8's variant 36): a wavetable oscillator that scans a bank of eight waves.
;   inputs 0 Master, 1 Position CV, 2 Wave CV        output 0 Out
;   parameters 0 Pitch, 1 Fine, 2 Wave, 3 Position, 4 CV amount, 5 Level, 6 Bank
; Audio rate. A slave oscillator: Master brings the master's increment (a MasterOsc's; E4's,
; 329.6 Hz, when nothing is plugged in), Pitch and Fine are a ratio to it (their routines send
; 2^((v - 64) / 12) as 8.16 and 2^((v - 64) / 1200) / 2, so the code only multiplies).
; A bank is eight waves of 256 samples of eight bits, and travels with the instance: three
; samples a word, the first in the word's low byte, 86 words a wave (a wave's 257th sample is the
; next wave's first, so reading two samples never leaves the wave). Bank's routine sends the
; bank's 688 words here when the patch is linked and when the knob moves (g1rom.bank_param).
; The phase's top byte is the sample, its low 16 bits the way to the next one; the place in the
; bank is Wave (0-7) + 8 p + 8 of the Wave CV (x4, whole waves), with p = Position + CV amount x
; 4 x Position CV held to 0..1: its whole part picks the wave, the rest the way to the wave
; after it (after the eighth, the first: the scan is a circle). The output is between two
; samples of each of the two waves and between the waves, times Level, at an oscillator's level
; (a quarter of the word). A sample is taken as half the word, so the step between two of them
; never passes 1.
; X data (26 words, then the bank's 688): [0] Pitch's ratio, [1] Fine's, [2] Wave, a number,
; [3] Position, [4] CV amount, [5] Level (written by their routines), [6] the phase,
; [7] $00FFFF, [8] a third, [9] $008000: a field eight bits wide, [10] $0FFFFF, [11] 1 ($7FFFFF),
; [12] the sample's number, [13] the way to the next sample, [14] the way to the next wave,
; [15] the next sample's field, [16] the lower wave's value, [17] the words of all this,
; [18]-[25] where each wave begins, from the module's first word, [26] the bank.
; r1 and r2 get their addresses through an accumulator: the n registers are not a module's to use.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 182 -> 155 cycles on the chip's dearest way (154 ->
; 145 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,x0            ; @in0  x0 = the master's increment
    move x:(r3),y0          ;       Pitch's ratio
    mpy y0,x0,a
    asl #$6,a,a
    move x:(r3+$1),y0       ;       Fine's, halved
    move a,x0
    mpy y0,x0,a
    asl a                   ;       a = the increment
    move x:(r3+$6),b        ;       the phase
    add a,b                 ;       it wraps in b1
    move x:$0,y1            ; @in1  y1 = Position CV
; --- the sample's number (the top byte) and the way to the next one (the low 16 bits)
    move b1,x:(r3+$6)
    move b1,x0
    move x0,a
    lsr #$10,a
    move y1,b
    move a1,x:(r3+$c)
    move x:(r3+$7),a        ;       $00FFFF
    and x0,a
; --- p = Position + CV amount x 4 x its CV, in 0..1
    lsl #$7,a
    asl #$2,b,b
    tst b
    clr b iflt              ;       below 0: 0
    move a1,x:(r3+$d)
    move b,y1               ;       (past 1: 1)
    move x:(r3+$4),x1       ;       CV amount
    mpy y1,x1,a
    move x:(r3+$3),b        ;       Position
    add a,b
    move x:(r3+$b),x1       ;       1
    cmp x1,b
    tgt x1,b
    move x:(r3+$2),x1       ;       Wave
; --- the wave: Wave + 8 p's whole part + 8 x 4 x the Wave CV's, modulo 8; the one after it
    move b1,x0              ;       x0 = p
    move x0,a
    lsr #$14,a              ;       8 p, 0..7
    move x:$0,y0            ; @in2  y0 = Wave CV
    move y0,b
    asl #$2,b,b
    tst b
    clr b iflt
    add x1,a
    move b1,x1
    move x1,b
    lsr #$14,b              ;       whole waves
    add b,a r3,b
    and #<$7,a              ;       a1 = the wave
    add #<$12,b
    add a,b
    add #<$1,a
    move b1,r1              ;       r1 -> where that wave begins
    and #<$7,a              ;       the one after it
    move r3,b
    add #<$12,b
    add a,b
    move x:(r3+$a),a        ;       $0FFFFF
    and x0,a b1,r2          ;       r2 -> where that one begins
    lsl #$3,a
    move x:(r3+$c),x0       ;       the sample's number
; --- the word of the sample: its number by 3, and which byte of the word it is
    move a1,x:(r3+$e)       ;       the way to the next wave
    move x:(r3+$8),y0       ;       a third
    mpy y0,x0,a
    move x:(r3+$9),y0       ;       eight bits wide
    tfr x0,a a1,x1          ;       x1 = the word, 0..85
    sub x1,a
    sub x1,a
    sub x1,a                ;       the byte, 0..2
    lsl #$3,a
    add y0,a
    move r3,b
    add x1,b a1,y1          ;       y1 = the sample's field
    add #<$8,a
; --- r1, r2: the sample's word in the wave and in the next wave
    move a1,x:(r3+$f)       ;       the next sample's (past the word's top: the next word's low byte)
    tfr b,a x:(r1),x0
    add x0,a x:(r2),x0
    add x0,b
    move a1,r1
    move b1,r2
    move x:(r3+$d),y0       ;       y0 = the way to the next sample
; --- the lower wave: two samples, each half the word, and the value between them
    move x:(r1)+,a0         ;       the word and the one after it, side by side
    move x:(r1),a1
    extract y1,a,b          ;       the sample, in b0
    move x:(r3+$f),x1
    move b0,b
    lsl #$f,b               ;       as half the word
    move b1,x0
    extract x1,a,b          ;       the next sample
    move b0,b
    lsl #$f,b
    sub x0,b
    move b,x1
    mpy x1,y0,a
    add x0,a
    move x:(r3+$f),x1
; --- the upper wave the same way
    move a,x:(r3+$10)
    move x:(r2)+,a0
    move x:(r2),a1
    extract y1,a,b
    move b0,b
    lsl #$f,b
    move b1,x0
    extract x1,a,b
    move b0,b
    lsl #$f,b
    sub x0,b
    move b,x1
    mpy x1,y0,a
    add x0,a                ;       a = the upper wave's value
; --- between the waves, times Level
    move x:(r3+$10),x0      ;       the lower wave's
    sub x0,a
    move x:(r3+$e),y1
    move a,x1
    mpy y1,x1,a r3,b
    add x0,a
    move x:(r3+$11),x0      ;       the words of all this
    add x0,b a,x0
    move x:(r3+$5),y0       ;       Level
    mpy y0,x0,a b1,r3
    asr a                   ;       a quarter of the word
    nop                     ;       the next module's word 0 goes here
    move a,x:$0             ; @out0 Out
