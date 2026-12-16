; Slope (G1-Mods, frame8's variant 40): a slope generator, after Serge's slope generator and Buchla's 281.
;   inputs 0 In, 1 Trig, 2 Both         outputs 0 Out, 1 EOR, 2 EOC
;   parameters 0 Rise, 1 Fall, 2 Shape, 3 Mode (Once, Hold, Cycle), 4 Level
; Control rate (24 kHz). One value v, from 0 to the top H (the logic high), and where it is going, the
; target: the top while R (a rise) is on, else In (held between 0 and the top). v moves towards the target
; at the rise's speed going up and the fall's going down, and stops on it. So with nothing on Trig, Out
; follows In slowed down (a slew); a trigger turns R on, v rises to the top, where R ends, and falls back to
; In. Mode: Once, a rising edge on Trig starts a rise from wherever v is; Hold, R is Trig's gate, so v
; rises and stays at the top while Trig is high; Cycle, as Once, and the end of each fall starts the next.
; The shape: v changes by dv = g(v) k a tick, k the time's (1 / (T 24000) of the whole way), g(v) =
; alpha + beta v with the integral of 1 / g over 0..1 equal to 1, so the time is the same at any shape;
; g(1) / g(0) is 1/64 (log: fast first) at Shape 0, 1 at 64, 64 (exp: slow first) at 127. The same g up
; and down: a fall is its rise backwards.
; The time: Rise's and Fall's words are L = s << 18 | F (18 bits), dv = G (2 - F) 2^-s, G = g / 32, v from
; 0 to H = 1/4. L grows with the time, an octave each 1 << 18, so Both ($8000 a unit) is taken off it as
; it comes: a unit is an eighth of an octave (2 - F is 2^(1 - F) within 6 %; the knobs' own words are
; exact). One shift splits L into s (b1) and F (b0); s is kept from going below 0.
; EOR is high but while v rises; EOC is high while v rests where it was going and R is off (in Cycle, one
; tick at the bottom each round). The LED is lit while v is above half the top (the 68k reads [9]).
; X data (14 words), in the order the code meets them:
; [0] H, [1] ARR (the last tick got where it was going), [2] R, [3] CYC, [4] HOLD (Mode's masks),
; [5] GATE (Trig's gate last tick), [6] NHOLD, [7] B, [8] A (Shape: G / 2 = A + B v), [9] v, [10] v's low
; word, [11] LRISE, [12] LFALL, [13] LEVEL.
; Word 0 runs in the previous module's nop slot, before that module's last instruction (no a or b, and
; not r2, which that instruction may use); no branch; r2 walks the data and ends past it, where r3 has to be.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 83 -> 77 cycles on the chip's dearest way (69 -> 68
; as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,y1            ; @in1  y1 = Trig
    move r3,r2              ;       (not in word 0: the previous module's last instruction may use r2)
    move x:(r2)+,x1         ;       x1 = H
    move x:(r2)+,a          ;       a = ARR
    move x:(r2)+,b          ;       b = R
; R ends where the last tick got to the top; EOC: got where it was going, R off
    sub b,a   x:(r2)+,x0    ;       ARR - R: above 0 at rest, below 0 still on its way up; x0 = CYC
    clr a iflt              ;       a = EOC, H or 0
    clr b ifge
    move a,x:$0             ; @out2 EOC
    and x0,a  x:(r2)+,x0    ;       in Cycle the end of a fall ...; x0 = HOLD
    max a,b   x:(r2),y0     ;       ... starts the next rise; y0 = the last tick's gate
; Trig: its gate (above 0), whose rising edge starts a rise
    tfr y1,a                ;       a = Trig
    tst a
    tfr x1,a ifgt
    clr a ifle              ;       a = the gate, H or 0
    cmp y0,a  a,x:(r2)+     ;       above the last: an edge; the gate kept
    tfr x1,b ifgt
    and x0,a  x:(r2)+,x0    ;       the gate in Hold; x0 = NHOLD
    and x0,b
    add a,b                 ;       b = R: in Hold, the gate
    move x:$0,a             ; @in0  a = In
; the target: the top while R, else In from 0 to the top
    move b,x:(r3+$2)
    tst a     x:(r2)+,x0 b,y0   ;   x0 = B; y0 = R
    clr a iflt
    add y0,a  x:(r2)+,b     ;       R lifts it over the top; b = A
    cmp x1,a  x:(r2)+,y1    ;       y1 = v
    tfr x1,a ifgt           ;       a = the target
    mac x0,y1,b x:(r2)+,y0  ;       b = G / 2 = A + B v; y0 = v's low word
    tfr y1,b  b,x0          ;       x0 = G / 2
    move y0,b0              ;       b = v (48 bits: not "sub y,a", which G1-Emu's JIT gets wrong in a block)
    sub b,a   x:(r2)+,b     ;       a = d, the way to go; b = LRISE
    move x:(r2)+,x1         ;       x1 = LFALL
    tlt x1,b                ;       going down: LFALL
; Both: an eighth of an octave a unit, positive shorter
    move x:$0,x1            ; @in2  x1 = Both
    sub x1,b
    asr #$12,b,b            ;       b1 = the shift s, b0 = the fraction F
    tst b
    clr b iflt              ;       s no less than 0
    move b0,y0              ;       y0 = F
    tfr x0,b  b1,x1         ;       x1 = s
    asl #$2,b,b             ;       2 G
    macsu -x0,y0,b          ;       G (2 - F): macsu reads F unsigned, as 0 .. 2
    normf x1,b              ;       b = dv = G (2 - F) 2^-s
; the step: d, if it is no more than dv (arrived), else dv the way d goes
    tst a
    neg b iflt
    cmpm b,a                ;       |d| - dv
    tfr a,b ifle            ;       b = the step
    move x:(r3),a
    clr a ifgt              ;       a = ARR
    tst b     x:(r2)+,x0    ;       x0 = LEVEL
    move a,x:(r3+$1)
    move x:(r3),a
    clr a ifgt              ;       a = EOR: high but while rising
    tfr y1,a a,x:$0         ; @out1  EOR; a = v (y1 still has it, and its low word ...
    move x:(r3+$a),a0       ;       ... from the data)
    add a,b
    move b,x:(r3+$9)
    move b0,x:(r3+$a)
    move r2,r3              ;       r3 -> past the data (r2 has read all 14 words)
    move b,x1
    mpy x1,x0,b             ;       Out = v Level
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
