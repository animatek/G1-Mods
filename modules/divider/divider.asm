; Divider (G1-Mods, frame40's variant 1): a rotating clock divider with two rows of buttons.
; From NM 3.03 Dirty (its type 126), written again for this dialect.
;   inputs 0 Clk, 1 Rst, 2 Rot A CV, 3 Rot B CV       outputs 0 A, 1 B, 2 Logic, 3 Val
;   parameters 0-15 lane A's buttons, 16-31 lane B's, 32 Rot A, 33 Rot B, 34 Logic, 35 Span (1-16)
; Control rate. Sixteen counters count the clock's rising edges, one for each division /1 to /16; a
; division fires on every 1st, 2nd ... 16th clock. A lane's button k marks division k, and the lane's
; gate is "a marked division fires". Rot (with its CV, four steps a unit) turns the divisions under the
; buttons: at 1 the /2 button hears /3. Span N says that only the N lowest divisions turn, among
; themselves; the rest stand still. Logic is AND, OR, XOR, NAND, NOR or XNOR of the two gates. Val is a
; level: the same operation, bit by bit, on the two lanes' marked divisions that fired, read as a
; binary fraction with /1 as the top bit (half a full level), held between clocks.
; Rst is beat 0: every counter starts again at its full count, so division d fires d clocks later, and a
; division's gate plugged into Rst makes a loop of that length.
; A clock's edge is worked out over four ticks: the counters on the edge's own, then lane A, lane B, and
; the logic with Val, which puts all four outputs out together. The gates are high from that tick, three
; after the edge (1/8000 s), until the clock falls; a clock shorter than that still gives one tick.
; Three LEDs: A, B, Logic.
; X data (77 words): [0] KTH, [1] KHI, [2] KM16, [3] K1, [4] ROTA, [5] ROTB, [6] LOGIC, [7] SPANN,
;   [8] PCLK, [9] PRST, [10] PH, [11] WIN, [12] F, [13] TM, [14] TLOW, [15] TMASK, [16] HITA,
;   [17] HITB, [18] SA, [19] SB, [20] HA, [21] HB, [22] HL, [23] HV, [24] TINV, [25] T1, [26] T2,
;   [27] T3, [28] LEDW, [29-44] the counters C0-C15, [45-60] lane A's buttons, [61-76] lane B's.
; r3 stays at the data's start; r2 walks the counters and the buttons. Word 0 runs in the previous
; module's nop slot (no a or b); no branch lands on the nop slot or after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 287 -> 266 cycles on the chip's dearest way (263 ->
; 256 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,x0            ; @in0  x0 = Clk
    move x:(r3+$1),y1           ;       y1 = high
; Rst: a rising edge starts every counter again at its full count
    clr b x:$0,x1           ; @in1  x1 = Rst
    tfr x1,a x:(r3),y0      ;       y0 = the threshold
    cmp y0,a
    tfr y1,b ifgt
    move x:(r3+$9),a
    move b1,x:(r3+$9)
    sub a,b
    ble clk
    lua (r3+$1d),r2
    move #$1,x1
    move x1,x:(r2)+
    move #$2,x1
    move x1,x:(r2)+
    move #$3,x1
    move x1,x:(r2)+
    move #$4,x1
    move x1,x:(r2)+
    move #$5,x1
    move x1,x:(r2)+
    move #$6,x1
    move x1,x:(r2)+
    move #$7,x1
    move x1,x:(r2)+
    move #$8,x1
    move x1,x:(r2)+
    move #$9,x1
    move x1,x:(r2)+
    move #$a,x1
    move x1,x:(r2)+
    move #$b,x1
    move x1,x:(r2)+
    move #$c,x1
    move x1,x:(r2)+
    move #$d,x1
    move x1,x:(r2)+
    move #$e,x1
    move x1,x:(r2)+
    move #$f,x1
    move x1,x:(r2)+
    move #$10,x1
    move x1,x:(r2)+
; Clk: a rising edge counts every division down; the ones that reach 0 fire and start again
clk:
    clr b
    tfr x0,a
    cmp y0,a
    tfr y1,b ifgt
    move x:(r3+$8),a
    move b1,x:(r3+$8)
    sub a,b
    ble phase               ;       no edge: the next step of the last one
    lua (r3+$2c),r2           ;       division 16 first: it ends in bit 15
    clr b #$1,x1            ;       x1 = a counter's unit
    asl b
    move x:(r3+$3),y1            ;       y1 = 1, a bit
    move x:(r2),a
    sub x1,a #$10,x0
    tfr x0,a ifeq           ;       division 16 fires, and starts again
    add y1,b ifeq
    asl b a1,x:(r2)-
    move x:(r2),a
    sub x1,a #$f,x0
    tfr x0,a ifeq           ;       division 15 fires, and starts again
    add y1,b ifeq
    asl b a1,x:(r2)-
    move x:(r2),a
    sub x1,a #$e,x0
    tfr x0,a ifeq           ;       division 14 fires, and starts again
    add y1,b ifeq
    asl b a1,x:(r2)-
    move x:(r2),a
    sub x1,a #$d,x0
    tfr x0,a ifeq           ;       division 13 fires, and starts again
    add y1,b ifeq
    asl b a1,x:(r2)-
    move x:(r2),a
    sub x1,a #$c,x0
    tfr x0,a ifeq           ;       division 12 fires, and starts again
    add y1,b ifeq
    asl b a1,x:(r2)-
    move x:(r2),a
    sub x1,a #$b,x0
    tfr x0,a ifeq           ;       division 11 fires, and starts again
    add y1,b ifeq
    asl b a1,x:(r2)-
    move x:(r2),a
    sub x1,a #$a,x0
    tfr x0,a ifeq           ;       division 10 fires, and starts again
    add y1,b ifeq
    asl b a1,x:(r2)-
    move x:(r2),a
    sub x1,a #$9,x0
    tfr x0,a ifeq           ;       division 9 fires, and starts again
    add y1,b ifeq
    asl b a1,x:(r2)-
    move x:(r2),a
    sub x1,a #$8,x0
    tfr x0,a ifeq           ;       division 8 fires, and starts again
    add y1,b ifeq
    asl b a1,x:(r2)-
    move x:(r2),a
    sub x1,a #$7,x0
    tfr x0,a ifeq           ;       division 7 fires, and starts again
    add y1,b ifeq
    asl b a1,x:(r2)-
    move x:(r2),a
    sub x1,a #$6,x0
    tfr x0,a ifeq           ;       division 6 fires, and starts again
    add y1,b ifeq
    asl b a1,x:(r2)-
    move x:(r2),a
    sub x1,a #$5,x0
    tfr x0,a ifeq           ;       division 5 fires, and starts again
    add y1,b ifeq
    asl b a1,x:(r2)-
    move x:(r2),a
    sub x1,a #$4,x0
    tfr x0,a ifeq           ;       division 4 fires, and starts again
    add y1,b ifeq
    asl b a1,x:(r2)-
    move x:(r2),a
    sub x1,a #$3,x0
    tfr x0,a ifeq           ;       division 3 fires, and starts again
    add y1,b ifeq
    asl b a1,x:(r2)-
    move x:(r2),a
    sub x1,a #$2,x0
    tfr x0,a ifeq           ;       division 2 fires, and starts again
    add y1,b ifeq
    asl b a1,x:(r2)-
    move x:(r2),a
    sub x1,a #$1,x0
    tfr x0,a ifeq           ;       division 1 fires, and starts again
    add y1,b ifeq
    clr a a1,x:(r2)-
    move b1,x:(r3+$c)
    move a1,x:(r3+$b)           ;       the gates are out when the logic's tick has them
    move a1,x:(r3+$1c)
    move y1,x:(r3+$a)            ;       next tick: lane A
    bra hop1                ;       to outs, in three hops: a short branch reaches 255 words
phase:
    move x:(r3+$a),a
    tst a
    beq hop1
    cmp #<$2,a
    beq laneb
    bgt logic
; tick 2: the span's mask, and lane A
    move x:(r3+$7),x0
    move x:(r3+$3),a
    lsl x0,a
    sub #<$1,a
    lua (r3+$2d),r2
    move a1,x:(r3+$f)         ;       the N lowest divisions
    clr b                   ;       lane A: its sixteen buttons, each its own bit
    move x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b
    move x:$0,x0            ; @in2  Rot A CV
    move b1,x:(r3+$d)
    tfr x0,a
    asl #$2,a,a
    move x:(r3+$4),x1
    add x1,a
    lsr #$10,a
    and #<$f,a
    move x:(r3+$7),x0
    move a1,x1
    tfr x1,a                ;       the turn, 0..15
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    move x:(r3+$7),b
    move a1,x0              ;       x0 = the turn within the span
    sub x0,b
    move x:(r3+$c),a
    move x:(r3+$f),y0
    and y0,a b1,x1          ;       x1 = N - it
    move a1,x:(r3+$e)          ;       the N lowest divisions that fired
    lsr x0,a
    move x:(r3+$e),b
    lsl x1,b
    move x:(r3+$1),y1
    move b1,x1
    or x1,a
    move x:(r3+$c),b
    move x:(r3+$e),x1
    eor x1,b                ;       the divisions above the span, as they are
    and y0,a                ;       turned among themselves
    move b1,x1
    or x1,a
    move x:(r3+$d),x1
    and x1,a                ;       the marked ones that fired
    clr b
    tst a
    tfr y1,b ifne
    move a1,x:(r3+$10)
    clr a
    add #<$2,a
    move b1,x:(r3+$12)
    move a1,x:(r3+$a)
hop1:
    bra hop2
; tick 3: lane B
laneb:
    lua (r3+$3d),r2
    clr b                   ;       lane B: its sixteen buttons, each its own bit
    move x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b
    move x:$0,x0            ; @in3  Rot B CV
    move b1,x:(r3+$d)
    tfr x0,a
    asl #$2,a,a
    move x:(r3+$5),x1
    add x1,a
    lsr #$10,a
    and #<$f,a
    move x:(r3+$7),x0
    move a1,x1
    tfr x1,a                ;       the turn, 0..15
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    tfr a,b
    sub x0,b
    tfr b,a ifge
    move x:(r3+$7),b
    move a1,x0              ;       x0 = the turn within the span
    sub x0,b
    move x:(r3+$c),a
    move x:(r3+$f),y0
    and y0,a b1,x1          ;       x1 = N - it
    move a1,x:(r3+$e)          ;       the N lowest divisions that fired
    lsr x0,a
    move x:(r3+$e),b
    lsl x1,b
    move x:(r3+$1),y1
    move b1,x1
    or x1,a
    move x:(r3+$c),b
    move x:(r3+$e),x1
    eor x1,b                ;       the divisions above the span, as they are
    and y0,a                ;       turned among themselves
    move b1,x1
    or x1,a
    move x:(r3+$d),x1
    and x1,a                ;       the marked ones that fired
    clr b
    tst a
    tfr y1,b ifne
    move a1,x:(r3+$11)
    clr a
    add #<$3,a
    move b1,x:(r3+$13)
    move a1,x:(r3+$a)
hop2:
    bra outs
; tick 4: the logic of the two gates, Val, and all of it out
logic:
    move x:(r3+$12),x0
    move x:(r3+$13),x1
    tfr x0,b
    and x1,b
    move x:(r3+$6),a
    move b1,x:(r3+$19)            ;       AND
    tfr x0,b
    or x1,b
    move b1,x:(r3+$1a)            ;       OR
    tfr x0,b
    eor x1,b #$0,x1
    move x:(r3+$1),x0
    move b1,x:(r3+$1b)            ;       XOR
    tfr a,b
    sub #<$3,b
    tfr b,a ifge            ;       a = which of the three
    tfr x1,b
    tfr x0,b ifge           ;       b = high when it is inverted
    move x:(r3+$1a),x0
    move b1,x:(r3+$18)
    move x:(r3+$1b),b
    cmp #<$1,a
    tfr x0,b ifeq
    move x:(r3+$19),x0
    tst a
    tfr x0,b ifeq
    move x:(r3+$18),x0
    eor x0,b
    move x:(r3+$10),x0          ;       Val: the same on the two lanes' divisions, bit by bit
    move b1,x:(r3+$16)
    move x:(r3+$11),x1
    tfr x0,b
    eor x1,b
    move b1,x:(r3+$1b)
    tfr x0,b
    or x1,b
    move b1,x:(r3+$1a)
    tfr x0,b
    and x1,b
    move x:(r3+$1a),x1
    cmp #<$1,a
    tfr x1,b ifeq
    move x:(r3+$1b),x1
    cmp #<$2,a
    tfr x1,b ifeq
    move x:(r3+$2),x1
    move x:(r3+$18),a
    tst a #$0,x0
    tfr x0,a
    tfr x1,a ifne           ;       all 16 bits flipped when it is inverted
    move a1,x0
    eor x0,b
    tfr b,a
    clr b
    lsr a
    rol b
    lsr a
    rol b
    lsr a
    rol b
    lsr a
    rol b
    lsr a
    rol b
    lsr a
    rol b
    lsr a
    rol b
    lsr a
    rol b
    lsr a
    rol b
    lsr a
    rol b
    lsr a
    rol b
    lsr a
    rol b
    lsr a
    rol b
    lsr a
    rol b
    lsr a
    rol b
    lsr a
    rol b
    lsl #$5,b               ;       /1 is bit 20: half the logic high
    move x:(r3+$12),x0
    move b1,x:(r3+$17)
    move x:(r3+$13),x1
    tfr x0,a                ;       the LEDs: a gate is bit 21
    lsr #$15,a
    tfr x1,b
    lsr #$14,b
    move x0,x:(r3+$14)
    move b1,x0
    move x:(r3+$16),b
    lsr #$13,b
    move x1,x:(r3+$15)
    or x0,a b1,x0
    or x0,a
    move x:(r3+$3),x0
    move a1,x:(r3+$1c)
    clr a
    move x0,x:(r3+$b)
    move a1,x:(r3+$a)
; every tick: the gates while they are out, Val always
outs:
    move x:(r3+$b),b            ;       b = are the gates out, as this tick finds it
    move x:(r3+$8),a
    tst a
    bne keep
    move a1,x:(r3+$b)           ;       the clock is low: this tick is their last
    move a1,x:(r3+$1c)
keep:
    move x:(r3+$14),x0
    clr a
    tst b
    tfr x0,a ifne
    move x:(r3+$15),x0
    clr a a,x:$0            ; @out0  A
    tst b
    tfr x0,a ifne
    move x:(r3+$16),x0
    clr a a,x:$0            ; @out1  B
    tst b
    lua (r3+$3f),r3
    tfr x0,a ifne
    move a,x:$0             ; @out2 Logic
    move x:(r3-$28),a
    lua (r3+$e),r3    ;       r3 -> past the data
    nop                     ;       the next module's word 0 goes here
    move a,x:$0             ; @out3 Val
