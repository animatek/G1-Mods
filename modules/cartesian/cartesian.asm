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
; A cycle an instruction, 2 for a move by displacement, 3 for a lua, 4 for a branch; a tick with an event is
; the one charged (161 on the dearest, a clock in XY; 189 before 2026-12-15, the same values out, tick for
; tick): the words an event meets lie after the inputs' in its order and are read through r2 as it goes on
; from them; the way of Clk Y on a path falls through from its test to the outputs (the others jump); the step
; a search starts from comes as q + 1, so the window is turned once (and a path's Clk Y, which starts on the
; step itself, reads S as it is); an event leaves the gate's owner and the cell Out plays in b and x1 for the
; outputs; the clocks are read again, and Out written, in the parallel moves of instructions that compute.
; X data (112 words): [0] CX, [1] PX, [2] CY, [3] PY, [4] CR, [5] PR: each input's last value and its edge
;   waiting; [6] GA: whose gate (0 none, 1 Clk X's, 2 Clk Y's) or armed (3); [7] MODE; [8] PATHK; [9] YOFF,
;   the paths Clk Y has added; [10] S, the step; [11] CELL; [12] RANGE; [13] $F000; [14] ON, bit c when cell
;   c is on; [15] VCELL, the cell Out plays; [16-31] the values; [32-47] the windows; [48-111] the paths:
;   path p's steps 4w..4w+3 in word 48 + 16 w + p, four bits each.
; r3 stays at the data's start until the outputs; r2 walks the inputs' words and the event's, then points
; into the values, windows and paths. Word 0 runs in the previous module's nop slot (no a or b); no branch
; lands on the nop slot or after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 183 -> 170 cycles on the chip's dearest way (161 ->
; 157 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,x0            ; @in0  x0 = Clk X
    move r3,r2
    move x:$0,x1            ; @in1  x1 = Clk Y
    move x:$0,y0            ; @in2  y0 = Rst
; the edges: an input above 0 that was not before is waiting
    tfr x0,b  x:(r2),a      ;       b = Clk X; a = its last value
    tst a  x0,x:(r2)+
    clr b ifgt              ;       it was high before: no edge
    tst b  x:(r2),a
    tfr b,a ifgt
    move a1,x:(r2)+         ;       PX
    tfr x1,b  x:(r2),a
    tst a  x1,x:(r2)+
    clr b ifgt
    tst b  x:(r2),a
    tfr b,a ifgt
    move a1,x:(r2)+         ;       PY
    tfr y0,b  x:(r2),a
    tst a  y0,x:(r2)+
    clr b ifgt
    tst b  x:(r2),a
    tfr b,a ifgt
; one event: Rst, then Clk Y, then Clk X
    tst a a1,x:(r2)+        ;       PR; r2 at GA
    bne evr
    move x:(r3+$3),a
    tst a
    bne evy
    move x:(r3+$1),a
    tst a
    beq outs
; Clk X
    clr a  x:(r2),b         ;       b = GA
    move a1,x:(r3+$1)       ;       PX done
    add #<$1,a
    cmp #<$3,b
    move a1,y0              ;       the event: Clk X
    beq start               ;       armed: the first cell
    cmp a,b
    clr b ifeq
    move b1,x:(r2)+         ;       a gate that followed Clk X falls now
    move x:(r2)+,b          ;       MODE (r2 at PATHK)
    tst b
    bne snakex
    move x:(r3+$b),b        ;       XY: from the cell, on Rows, in its row
    move r3,r2
; XY: b = the step it is on, r2 = the data + the path (Rows 0, Cols 2); the row's (the column's) four steps
line:
    tfr b,a
    add #<$1,b
    and #<$c,a
    move b1,x1              ;       x1 = q + 1
    move a1,x0
    move x:(r3+$d),a        ;       $F000 >> (q & $C)
    lsr x0,a
    move a1,x0
    move x:(r2+$20),a       ;       the path's window
    and x0,a
    bra rot
; no event (or none that moves): what an event leaves for the outputs, from the data
outs:
    move x:(r3+$6),b        ;       whose gate
    move x:(r3+$f),x1       ;       VCELL
    move x:(r3+$b),y0       ;       the cell
    bra outs1
snakex:
    move x:(r2)+,y1         ;       a path: Path
    move x:(r2)+,a          ;       YOFF
    move x:(r2)+,b          ;       from the step, on it
    add #<$1,b
    move b1,x1
    bra snake2
; Clk Y
evy:
    clr a  x:(r2),b         ;       b = GA
    move a1,x:(r3+$3)       ;       PY done
    add #<$2,a
    cmp #<$3,b
    move a1,y0              ;       the event: Clk Y
    beq start               ;       armed: the first cell
    cmp a,b
    clr b ifeq
    move b1,x:(r2)+         ;       a gate that followed Clk Y falls now
    move x:(r2)+,b          ;       MODE (r2 at PATHK)
    tst b
    bne snakey
    move x:(r3+$b),a        ;       XY: from the cell's place on Cols (its transpose), in its column
    tfr a,b
    lsl #$4,b
    add a,b
    lsr #$2,b
    and #<$f,b              ;       ((cell * 17) >> 2) & 15
    lua (r3+$2),r2          ;       on Cols
    tfr b,a                 ;       (as at line)
    add #<$1,b
    and #<$c,a
    move b1,x1
    move a1,x0
    move x:(r3+$d),a
    lsr x0,a
    move a1,x0
    move x:(r2+$20),a
    and x0,a
    bra rot
; Rst
evr:
    clr a
    move a1,x:(r3+$5)       ;       PR done
    move a1,x:(r3+$9)       ;       Path's own path
    add #<$3,a
    move a1,y0              ;       the event: Rst
    move a1,x:(r2)          ;       armed, even if no cell is on
start:
    move x:(r3+$7),a
    tst a #$0,x1            ;       from step 15: step 0 is the first one looked at (q + 1 = 16, as 0)
    beq rows
    move x:(r3+$9),y1       ;       a path: YOFF
    move x:(r3+$8),a        ;       Path
    bra snake2
rows:
    move r3,r2              ;       XY: on Rows, the whole window
    move x:(r2+$20),a
    bra rot
snakey:
    move x:(r2)+,y1         ;       a path: Path
    move x:(r2),a           ;       the next path
    add #<$1,a
    and #<$f,a
    move a1,x:(r2)+         ;       YOFF
    move x:(r2),x1          ;       the step itself is the first one looked at: q + 1 = S
snake2:
    add y1,a r3,y1
    and #<$f,a              ;       p = Path + YOFF
    add y1,a
    move a1,r2              ;       r2 = the data + p
    move x:(r2+$20),a       ;       the path's window
; the search: r2 = the data + the path, x1 = the step it is on and one, a = the steps it may go to
rot:
    tfr a,b
    asr #$10,b,b            ;       a copy of it sixteen bits under it
    add a,b
    asl x1,b,b              ;       turned left by q + 1 (sixteen, or none, is all the way round)
    lsl #$8,b
    lsr #$8,b               ;       its sixteen bits
    beq outs                ;       no step is on: it holds
    move b1,a
    clb a,b                 ;       b1 = -7 - n: n steps are off before the next that is on
    tfr x1,b b1,x0
    sub x0,b
    add #<$9,b
    and #<$f,b              ;       the step, q + 1 + n
    tfr b,a
    move b1,x:(r3+$a)
    and #<$c,b
    lsl #$2,b               ;       16 (step / 4): the path's word for the step is r2 + that, + 48
    move r2,x0
    add x0,b
    and #<$3,a
    move b1,r2
    lsl #$2,a
    move x:(r3+$e),b        ;       ON
    move a1,x0              ;       4 (step & 3)
    move x:(r2+$30),a       ;       four cells of the path
    lsr x0,a
    and #<$f,a
    move a1,x:(r3+$b)       ;       the cell
    move a1,x0
    lsr x0,b
    move x:(r3+$f),a        ;       VCELL
    and #<$1,b              ;       the cell is on (in Skip always)
    tfr x0,a ifne           ;       on: Out plays it
    tfr y0,b ifne           ;       on: the gate follows the event's clock; off: no gate (b = 0)
    move a1,x:(r3+$f)
    tfr y0,a a1,x1          ;       x1 = VCELL
    cmp #<$3,a
    tfr y0,b ifeq           ;       Rst: armed, on or off
    move x0,y0              ;       y0 = the cell
    move b1,x:(r3+$6)       ;       b = whose gate
; every tick: Out, Gate, X, Y, from b = whose gate, x1 = VCELL, y0 = the cell
outs1:
    move r3,a
    add x1,a  x:$0,x0       ; @in0  x0 = Clk X
    move a1,r2
    move x:(r3+$c),y1       ;       Range
    move x:(r2+$10),x1      ;       its value
    mpy y1,x1,a  x:$0,x1    ; @in1  x1 = Clk Y
    clr a  a,x:$0           ; @out0 Out (a before the clr)
    cmp #<$1,b
    tfr x0,a ifeq
    cmp #<$2,b
    tfr x1,a ifeq
    clr b  #$20,y1          ;       y1 = a logic high
    tst a
    tfr y1,b ifgt
    move b,x:$0             ; @out1 Gate
    move r3,b
    add #<$38,b
    add #<$38,b             ;       the data's end, 112 words on
    tfr y0,a
    tfr a,b b1,r3           ;       r3 -> past the data
    and #<$3,a
    lsl #$13,a              ;       the column, a quarter of a logic high each
    and #<$c,b
    move a,x:$0             ; @out2 X
    lsl #$11,b              ;       the row
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out3 Y
