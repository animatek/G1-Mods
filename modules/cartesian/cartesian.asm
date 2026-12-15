; Cartesian (G1-Mods, frame40's variant 4): a 4 x 4 Cartesian sequencer with sixteen paths.
;   inputs 0 Clk X, 1 Clk Y, 2 Rst        outputs 0 Out, 1 Gate, 2 X, 3 Y
;   parameters 0-15 the cells' values, 16-31 their switches, 32 Path (0 XY, 1-16 a path: its routine writes
;   PATHK, the path 0-15, and MODE, 0 for XY), 33 Range, 34 Off (Skip 0, Wait 1)
; Control rate. A cell is 4 * row + column (0-15). Every move is a search along a path for the next step
; whose cell is on: path p's window (an X word the switches' routine writes, cartesian_access.s) has bit
; 15 - t set when the cell of its step t is on. From step q the window is turned left by q + 1 inside its
; sixteen bits (a copy of it sixteen bits under it, shifted with it), so that its top bit is step q + 1,
; and its leading zeros (clb) are the steps that are off before the next one that is on: n, and the step
; is q + 1 + n. A window with no bit set holds: nothing moves. In Wait (Off) the switches' routine writes every
; window whole, so a clock lands on every cell; ON (a bit a cell) says which are on: a move onto an off cell
; gives no gate and leaves Out on the last cell that was on (VCELL); the cell (X, Y, the LEDs) does move.
; - XY (Path 0): Clk X goes along the cell's row, as a search on the path Rows (0) with the window cut to the
;   row's four bits, from the cell; Clk Y down its column, on the path Cols (2) cut to the column's, from the
;   cell's place in that path (its transpose). Both wrap.
; - A path (Path 1-16): Clk X takes the path's next step (the path is Path's plus what Clk Y has added, round
;   the sixteen); Clk Y takes the next path, and the cell of the same step on it (or of the next step on after it).
; - Rst: back to the first cell that is on (a path's first step, Path's own path again; in XY the first
;   in rows; in Wait the first cell, on or off), and arms: the next clock, either, plays the first cell
;   instead of moving (a rest, if it is off).
; One event a tick: the edges are noted every tick, and the first of Rst, Clk Y, Clk X that is waiting is
; done; the others wait for the next ticks (two clocks at once: Y, the path or the row, then X).
; Out is VCELL's value times Range; Gate is high while the clock that moved last is high, from a move
; that found a cell that is on; X and Y are the cell's column and row, a quarter of a logic high each.
; X data (116 words): [0] CX, [1] PX, [2] CY, [3] PY, [4] CR, [5] PR: each input's last value and its edge
;   waiting; [6] GA: whose gate (0 none, 1 Clk X's, 2 Clk Y's) or armed (3); [7] CELL; [8] S, the step;
;   [9] YOFF, the paths Clk Y has added; [10] PATHK; [11] MODE; [12] RANGE; [13] HIGH; [14] $FFFF;
;   [15] $F000; [16] 15; [17] 2; [18] ON, bit c when cell c is on; [19] VCELL, the cell Out plays;
;   [20-35] the values; [36-51] the windows; [52-115] the paths: path p's steps 4w..4w+3 in word 52 + 16 w + p,
;   four bits each.
; r3 stays at the data's start; r2 walks the inputs' words, then points into the values, windows and
; paths. Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or after
; it.

    move x:$0,x0            ; @in0  x0 = Clk X
    move x:$0,x1            ; @in1  x1 = Clk Y
    move x:$0,y0            ; @in2  y0 = Rst
    move r3,r2
; the edges: an input above 0 that was not before is waiting
    move x:(r2),a
    clr b x0,x:(r2)+
    tst a
    tfr x0,b ifle           ;       b = Clk X, if it was not high before
    tst b x:(r2),a
    tfr b,a ifgt
    move a1,x:(r2)+         ;       PX
    move x:(r2),a
    clr b x1,x:(r2)+
    tst a
    tfr x1,b ifle
    tst b x:(r2),a
    tfr b,a ifgt
    move a1,x:(r2)+         ;       PY
    move x:(r2),a
    clr b y0,x:(r2)+
    tst a
    tfr y0,b ifle
    tst b x:(r2),a
    tfr b,a ifgt
    move a1,x:(r2)+         ;       PR
; one event: Rst, then Clk Y, then Clk X
    tst a
    bne evr
    move x:(r3+$3),a
    tst a
    bne evy
    move x:(r3+$1),a
    tst a
    beq outs
; Clk X
    clr a
    move a1,x:(r3+$1)       ;       PX done
    move a1,y1
    add #<$1,a
    move a1,y0              ;       the event: Clk X
    move x:(r3+$6),b
    cmp #<$3,b
    beq start               ;       armed: the first cell
    cmp a,b
    tfr y1,b ifeq
    move b1,x:(r3+$6)       ;       a gate that followed Clk X falls now
    move x:(r3+$b),b
    tst b
    bne snakex
    move x:(r3+$7),x1       ;       XY: from the cell, on Rows (y1 = 0), in its row
    bra line
snakex:
    move x:(r3+$8),x1       ;       a path: from the step, on it
    bra snake
; Clk Y
evy:
    clr a
    move a1,x:(r3+$3)       ;       PY done
    move a1,y1
    add #<$2,a
    move a1,y0              ;       the event: Clk Y
    move x:(r3+$6),b
    cmp #<$3,b
    beq start               ;       armed: the first cell
    cmp a,b
    tfr y1,b ifeq
    move b1,x:(r3+$6)       ;       a gate that followed Clk Y falls now
    move x:(r3+$b),b
    tst b
    bne snakey
    move x:(r3+$7),a        ;       XY: from the cell's place on Cols (its transpose), in its column
    tfr a,b
    lsl #$4,b
    add a,b
    lsr #$2,b
    and #<$f,b              ;       ((cell * 17) >> 2) & 15
    move b1,x1
    move x:(r3+$11),y1      ;       p = 2
    bra line
snakey:
    move x:(r3+$9),a        ;       a path: the next path
    add #<$1,a
    and #<$f,a
    move a1,x:(r3+$9)
    move x:(r3+$8),a        ;       from the step before: the step itself is the first one looked at
    add #<$f,a
    and #<$f,a
    move a1,x1
    bra snake
; Rst
evr:
    clr a
    move a1,x:(r3+$5)       ;       PR done
    move a1,x:(r3+$9)       ;       Path's own path
    add #<$3,a
    move a1,y0              ;       the event: Rst
    move a1,x:(r3+$6)       ;       armed, even if no cell is on
start:
    move x:(r3+$10),x1      ;       from step 15: step 0 is the first one looked at
    move #$0,y1             ;       XY: on Rows
    move x:(r3+$b),a
    tst a
    beq all
snake:
    move x:(r3+$a),a        ;       p = Path + YOFF
    move x:(r3+$9),y1
    add y1,a
    and #<$f,a
    move a1,y1
all:
    move x:(r3+$e),x0       ;       the whole window
    bra search
line:
    tfr x1,a                ;       the row's (the column's) four steps: $F000 >> (q & $C)
    and #<$c,a
    move a1,x0
    move x:(r3+$f),a
    lsr x0,a
    move a1,x0
; the search: y1 = the path, x1 = the step it is on, x0 = the steps it may go to
search:
    move r3,a
    add y1,a
    move a1,r2
    tfr x1,b                ;       (r2 is ready)
    move x:(r2+$24),a       ;       the path's window
    and x0,a
    tfr a,b
    asr #$10,b,b            ;       a copy of it sixteen bits under it
    add a,b
    asl x1,b,b
    asl b                   ;       turned left by q + 1
    lsl #$8,b
    lsr #$8,b               ;       its sixteen bits
    beq outs                ;       no step is on: it holds
    move b1,a
    clb a,b                 ;       b1 = -7 - n: n steps are off before the next that is on
    move b1,x0
    tfr x1,b
    sub x0,b
    add #<$a,b
    and #<$f,b              ;       the step, q + 1 + n
    move b1,x:(r3+$8)
    tfr b,a
    and #<$c,b
    lsl #$2,b               ;       16 (step / 4): the path's word for the step is r2 + that, + 52
    move r2,x0
    add x0,b
    move b1,r2
    and #<$3,a
    lsl #$2,a
    move a1,x0              ;       4 (step & 3)
    move x:(r2+$34),a       ;       four cells of the path
    lsr x0,a
    and #<$f,a
    move a1,x:(r3+$7)       ;       the cell
    move a1,x0
    move x:(r3+$12),b       ;       ON
    lsr x0,b
    move x:(r3+$13),a       ;       VCELL
    and #<$1,b              ;       the cell is on (in Skip always)
    tfr x0,a ifne           ;       on: Out plays it
    tfr y0,b ifne           ;       on: the gate follows the event's clock; off: no gate (b = 0)
    move a1,x:(r3+$13)
    tfr y0,a
    cmp #<$3,a
    tfr y0,b ifeq           ;       Rst: armed, on or off
    move b1,x:(r3+$6)
; every tick: Out, Gate, X, Y
outs:
    move x:(r3+$13),a       ;       VCELL
    move r3,x0
    add x0,a
    move a1,r2
    move x:(r3+$c),y1       ;       Range
    move x:$0,x0            ; @in0  x0 = Clk X
    move x:(r2+$14),x1      ;       its value
    mpy y1,x1,a
    move a,x:$0             ; @out0 Out
    move x:$0,x1            ; @in1  x1 = Clk Y
    move x:(r3+$6),a        ;       whose gate
    clr b
    cmp #<$1,a
    tfr x0,b ifeq
    cmp #<$2,a
    tfr x1,b ifeq
    move x:(r3+$d),y1
    clr a
    tst b
    tfr y1,a ifgt
    move a,x:$0             ; @out1 Gate
    move x:(r3+$7),a
    tfr a,b
    and #<$3,a
    lsl #$13,a              ;       the column, a quarter of a logic high each
    move a,x:$0             ; @out2 X
    and #<$c,b
    lsl #$11,b              ;       the row
    lua (r3+$3f),r3
    lua (r3+$35),r3         ;       r3 -> past the data
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out3 Y
