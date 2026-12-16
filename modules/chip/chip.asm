; Chip (G1-Mods, frame8's variant 22): a chip tune oscillator, the NES's, the Game Boy's and the
; SID's ways of making a wave, with their aliasing.
;   inputs 0 Master, 1 Shape CV        output 0 Out
;   parameters 0 Pitch, 1 Fine, 2 Mode (0-7), 3 Shape, 4 Level
; Audio rate. A slave oscillator: Master brings the master's increment (a MasterOsc's; E4's,
; 329.6 Hz, when nothing is plugged in), Pitch and Fine are a ratio to it (their routines send
; 2^((v - 64) / 12) as 8.16 and 2^((v - 64) / 1200) / 2, so the code only multiplies). Shape is
; the knob plus 4 times its CV, held to the knob's range.
; Mode 0 Pulse: a duty of 12.5, 25, 50 or 75 % (Shape in four steps: the NES's and GB's).
; Mode 1 Wave: 32 steps of 4 bits a period, from eight waves in X (Shape picks one, 16 knob
;   steps each): triangle, saw, square, sine, organ, clarinet, stairs, random.
; Mode 2 Noise: the NES's 15-bit shift register (bit 0 ^ bit 1 fed back), clocked 32 times a
;   period of the pitch; Shape 64 and up is its short mode (bit 0 ^ bit 6: loops of 93 steps,
;   the metallic tones).
; Mode 3 Tri: the NES's triangle, 32 steps of 4 bits.
; Mode 4 PWM: the SID's pulse, its width from Shape, 12 bits.
; Modes 5 and 6: the SID's combined waveforms, pulse with saw and pulse with triangle, here as
;   the 12-bit saw or triangle gated by the pulse and ANDed with itself shifted one bit (a
;   guess at the hollow sound, not reSID's measured tables).
; Mode 7 Noise23: the SID's 23-bit shift register (bit 22 ^ bit 17), clocked 16 times a period,
;   its top 8 bits the level.
; A module costs what its dearest sample costs. Three turns, one a sample (each 32,000 times a
; second): 0 the increment; 1 Shape with its CV, and the short noise's tap; 2 the pulse's
; threshold and where the chosen wave is, from their tables. The mode's code is reached by one
; jump: the distance is what Mode's routine sends. A shift register steps in its own mode only
; (they stepped in every mode: it was not heard), when the step it is clocked by has changed.
; Level's routine sends a quarter of Level.
; X data (35 words; the last is the first of the tables' 68: the four duties, then the
; eight waves, four nibbles a word):
; [0] this sample's turn, as its distance from the jump, [1] the increment,
; [2] Shape with its CV, [3] the 15-bit register's tap (1; 6 in its short mode),
; [4] the pulse's threshold on the phase / 2, [5] where the chosen wave's eight words are,
; [6] the 15-bit register,, [7] and the step it last stepped at, [8] the 23-bit register,,
; [9] and the even step it last stepped at, [10] 1, [11] -1, [12] 7.5 << 20: a nibble's middle,
; [13] 15, [14] $FFF, [15] 1 as a number, [16] $7FFFFF, [17] $FF0000, [18] Level, a quarter,
; [19] the words of this data, the tables with it, [20] turn 0: the next turn's distance,,
; [21] Pitch's ratio (8.16),, [22] Fine's, halved, [23] turn 1: the next turn's distance,,
; [24] Shape,, [25] $7F0000, the knob's top,, [26] Shape 64,, [27] 1,, [28] 6,
; [29] turn 2: the next turn's distance,, [30] where the four duties are,, [31] and the waves,
; [32] the sample's stream: the phase (one period is the whole word),,
; [33] the mode's code as its distance from the jump,
; [34] the first of the four duties: the tables start here, the four duties and the eight waves of eight words.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it. r1 points into the tables.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 127 -> 113 cycles on the chip's dearest way (104 ->
; 98 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,x0            ; @in0  x0 = the master's increment
    move x:(r3),r1     ;       the turn's word, the way to its code: straight into r1
jumpt:
    bra r1                  ;       @to t0 t1 t2
; === turn 0: the increment
t0:
    lua (r3+$14),r2
    move x:(r2)+,x1
    move x:(r2)+,y0
    mpy y0,x0,a x:(r2)+,y0
    asl #$6,a,a
    move x1,x:(r3)
    move a,x0
    mpy y0,x0,a
    asl a                   ;       inc: one cycle = the 24-bit word
    move a,x:(r3+$1)
    bra join
; === turn 1: Shape + 4 CV, held to the knob's range; Shape 64 and up: the short noise's tap
t1:
    lua (r3+$17),r2
    move x:$0,y1            ; @in1  y1 = Shape CV
    move x:(r2)+,x1
    move x1,x:(r3)
    tfr y1,a x:(r2)+,x1
    asl #$2,a,a
    add x1,a x:(r2)+,x1
    tst a
    clr a iflt
    cmp x1,a
    tfr x1,a ifgt
    move x:(r2)+,x1
    cmp x1,a x:(r2)+,b
    move x:(r2)+,x1
    tfr x1,b ifge
    move a1,x:(r3+$2)
    move b1,x:(r3+$3)
    bra join
; === turn 2: the pulse's threshold from the four duties (Shape in four steps); where the chosen wave is (Shape in
;     eight steps, eight words each)
t2:
    lua (r3+$1d),r2
    move x:(r3+$2),a
    lsr #$15,a              ;       0..3
    move x:(r2)+,x1
    move x1,x:(r3)
    move r3,b
    add a,b x:(r2)+,x1
    add x1,b
    move b1,r1
    move x:(r3+$2),a
    lsr #$14,a              ;       0..7
    lsl #$3,a
    move r3,b
    add a,b x:(r2)+,x1
    add x1,b x:(r1),x1
    move x1,x:(r3+$4)
    move b1,x:(r3+$5)
; === the sample: the phase, and to the mode's code with it in x0 and a1
join:
    lua (r3+$20),r2
    move x:(r3+$1),x1
    move x:(r2),a
    add x1,a
    move a1,x:(r2)+           ;       the new phase (wraps in a1)
    move x:(r2)+,b
    move b1,r1
    move a1,x0
jumpm:
    bra r1                  ;       @to pulse wave noise tri pwm cmb5 cmb6 noise23
; --- Mode 1, the GB's wave: nibble i of the chosen wave, i = the phase's top five bits
wave:
    move x0,a
    lsr #$15,a              ;       i / 4: the word
    move x:(r3+$5),x1
    add x1,a
    move x0,b
    move a1,r1
    lsr #$13,b
    move x:(r3+$d),y1
    lsl #$2,b               ;       4 i
    and y1,b                ;       4 (i & 3), with bit 3 and 2 of 15: 0, 4, 8 or 12
    move x:(r1),a           ;       the word
    move b1,x1
    lsr x1,a
    and y1,a                ;       the nibble
    bra nib
; --- Mode 3, the NES's triangle: step i -> 15 - i (i < 16), i - 16 (i >= 16)
tri:
    move x0,a
    lsr #$13,a
    move x:(r3+$d),y1
    and y1,a                ;       i & 15
    tfr x0,b
    tst b
    eor y1,a ifpl           ;       the first half: 15 - (i & 15)
nib:
    lsl #$14,a              ;       nibble << 20
    move x:(r3+$c),x1
    sub x1,a                ;       centred on 7.5
    bra out
; --- Mode 2, the NES's noise: the 15-bit register steps when the step (32 a period) has changed; its bit 0
noise:
    move x0,a
    lsr #$13,a
    move x:(r3+$7),x1
    eor x1,a a1,y1          ;       the step
    move x:(r3+$6),b
    beq nbit
    move b1,x0              ;       s
    move x:(r3+$3),y0
    lsr y0,b                ;       s >> tap
    move x0,a
    move b1,x1
    eor x1,a                ;       s ^ (s >> tap)
    move x:(r3+$f),x1
    and x1,a                ;       the feedback bit
    lsl #$e,a               ;       -> bit 14
    move x0,b
    lsr b a1,x1             ;       s >> 1
    or x1,b
    move y1,x:(r3+$7)
    move b1,x:(r3+$6)           ;       the new state (15 bits)
nbit:
    lsr b                   ;       its bit 0
    move x:(r3+$b),a
    move x:(r3+$a),x1
    tfr x1,a ifcs
    bra out
; --- Mode 7, the SID's noise: the 23-bit register (bit 22 ^ bit 17) steps when the even step (16 a period) has
;     changed; its top 8 bits the level
noise23:
    move x0,a
    lsr #$14,a
    move x:(r3+$9),x1
    eor x1,a a1,y1          ;       the even step
    move x:(r3+$8),b
    beq n23
    move y1,x:(r3+$9)
    move b1,x0              ;       s
    lsr #$11,b              ;       s >> 17
    move x0,a
    move b1,x1
    lsr #$16,a              ;       s >> 22
    eor x1,a
    move x:(r3+$f),x1
    and x1,a                ;       bit 22 ^ bit 17
    move x0,b
    lsl b a1,x1             ;       s << 1
    or x1,b
    move x:(r3+$10),x1
    and x1,b                ;       keep 23 bits
    move b1,x:(r3+$8)
n23:
    lsl b                   ;       bits 22..15 at the top of the word
    move x:(r3+$11),x1
    move b1,a
    and x1,a
    move x:(r3+$b),x1
    add x1,a
    bra out
; --- Mode 6, the SID's pulse with triangle: ((phase >> 11) & $fff) ^ (msb ? $fff : 0)
cmb6:
    move x0,a
    lsr #$b,a
    move x:(r3+$e),x1
    and x1,a
    tfr x0,b
    tst b
    eor x1,a ifmi           ;       $fff the other way in the second half
    bra cmb
; --- Mode 5, the SID's pulse with saw: the 12-bit saw
cmb5:
    move x0,a
    lsr #$c,a
cmb:
    move a1,y1              ;       the wave, 12 bits
    tfr y1,b
    lsr b
    move b1,x1
    and x1,a x0,b           ;       wave & (wave >> 1): the hollow combination
    lsr b
    move b1,x1
    tfr x1,b                ;       the phase / 2, a clean positive number
    move x:(r3+$2),x1
    cmp x1,b
    clr a ifge              ;       gated by the pulse: none after the width
    lsl #$c,a               ;       12 bits -> the top of the word
    move x:(r3+$b),x1
    add x1,a                ;       centred: 0..$fff000 -> +-
    bra out
; --- Mode 4, the SID's pulse: high while phase / 2 < Shape; Mode 0, the NES's: while it is under the duty
pwm:
    move x:(r3+$2),y1
    bra pw
pulse:
    move x:(r3+$4),y1
pw:
    move x0,b
    lsr b
    move b1,x1
    tfr x1,b                ;       the phase / 2, a clean positive number
    cmp y1,b
    move x:(r3+$a),a
    move x:(r3+$b),x1
    tfr x1,a ifge           ;       low after the threshold
; === Level. A mode leaves its value in a1, as the word is (what is over it does not count)
out:
    move x:(r3+$12),y1
    move a1,x0
    mpy x0,y1,b r3,a        ;       an oscillator's level: a quarter of the word
    move x:(r3+$13),x0
    add x0,a
    move a1,r3
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
