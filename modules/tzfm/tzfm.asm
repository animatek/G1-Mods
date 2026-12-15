; TZFM (G1-Mods, frame8's variant 2): a through-zero FM oscillator, a sine, with lag and sync.
;   inputs 0 Master, 1 CV, 2 FM, 3 Sync        output 0 Out
;   parameters 0 Pitch, 1 Fine, 2 Index, 3 CV amt, 4 Feedback, 5 Lag, 6 Sync
; Audio rate. A slave oscillator: Master brings the master's increment T (a MasterOsc's; E4's,
; 329.6 Hz, when nothing is plugged in), Pitch and Fine are a ratio to it (their routines send
; 2^((v - 64) / 12) as 8.16 and 2^((v - 64) / 1200) / 2, so the code only multiplies).
; Lag: T is followed by a one-pole lag in the pitch (log) domain before the ratio. Its log is
; Mitchell's, V = (e + 2m) / 64 for T = m 2^e (m 1/2..1, e from clb): e + 1 octaves and the
; fraction 2m - 1, linear in T within an octave; the lagged S += g (V - S), g from Lag's
; routine (all but 1 at Lag 0: S is V within a 24-bit step, 0.01 cent), S kept in 48 bits so
; that a slow lag's steps add up and never stall (with V - S cut to 24 bits for the multiply,
; S stops less than a step from V). Back: floor(64 S) = e + 1 is a shift, the fraction f = 2m - 1 gives
; (1 + f) / 4, shifted by e + 1 it is m 2^e.
; FM is linear and goes through zero: the increment is inc (1 + 32 m), m = FM * (Index + CV
; amt * CV * 4) / 2, so it turns negative and the phase runs backwards. The phase is the whole
; word (one cycle, wrapping by itself).
; Sync: a rising edge at Sync (below 0, then 0 or more) multiplies the phase by Sync's alpha:
; 0 for hard (the cycle starts again), 1/2 for soft (the phase pulled halfway to the cycle's
; start, which locks the oscillator to the input when it is near a multiple of it). Off, Sync's
; mask is 0, the input is kept as 0 and never has an edge.
; Feedback adds a quarter of the last output to the phase, a sine towards a saw. The sine is the
; parabola 4 p (1 - |p|), corrected by 0.225 (s |s| - s).
; X data (15 words), in the order the code reads them, each once through (r3)+, so r3 ends past
; them with no tail: [0] g (Lag), [1] S, [2] S's low word, [3] Pitch's ratio, [4] Fine's,
; [5] CV amt, [6] Index, [7] the phase, [8] Sync's mask, [9] Sync's alpha, [10] Sync's last
; value, [11] Feedback, [12] the last output, at full scale, [13] 1 ($7FFFFF), [14] 0.225.
; Word 0 runs in the previous module's nop slot (no a or b); there are no branches.

    move x:$0,x0            ; @in0  x0 = T, the master's increment
    tfr x0,a  x:(r3)+,y1    ;       y1 = g
    clb a,b                 ;       b1 = e
    normf b1,a              ;       a = m, 1/2..1
    asl #$11,b,b            ;       e / 64
    asr #$5,a,a             ;       m / 32
    add b,a                 ;       a = V, 48 bits
    move x:(r3)+,b          ;       S
    move x:(r3)+,b0
    sub b,a                 ;       V - S
    move a,x0
    mac x0,y1,b             ;       S += g (V - S)
    move b1,x:(r3-$2)
    move b0,x:(r3-$1)
    asr #$11,b,b            ;       b1 = e + 1, b0 = f = 2m - 1
    move b0,x0
    move b1,a
    neg a
    move a1,x1              ;       x1 = -(e + 1)
    move #$20,b             ;       1/4
    move #$10,y0            ;       1/8
    macsu y0,x0,b           ;       (1 + f) / 4: macsu reads f unsigned, as 0 .. 2
    normf x1,b              ;       T, lagged: (1 + f) / 4 2^(e + 1) = m 2^e
    move b,x0
    move x:(r3)+,y0         ;       Pitch's ratio
    mpy y0,x0,a  x:(r3)+,y0 ;       Fine's, halved
    asl #$6,a,a
    move a,x0
    mpy y0,x0,a  x:(r3)+,x0 ;       x0 = CV amt
    asl a
    move a,x1               ;       x1 = inc
; --- m = FM * (Index + CV amt * CV * 4) / 2
    move x:$0,b             ; @in1  CV
    asl #$2,b,b
    tst b
    clr b iflt              ;       below 0: 0
    move b,y1
    mpy x0,y1,a  x:(r3)+,b  ;       b = Index
    add a,b
    asr b
    move b,x0
    move x:$0,y0            ; @in2  y0 = FM
    mpy y0,x0,a             ;       m
    move a,y0
    mpy x1,y0,a             ;       inc m
    asl #$5,a,a
    add x1,a  x:(r3)+,b     ;       inc (1 + 32 m): through zero; b = the phase
; --- the phase, wrapping in a1
    add b,a
    move a1,x1              ;       x1 = the phase
; --- sync: an edge is the last value below 0 and this one not
    move x:$0,b             ; @in3  Sync
    move x:(r3)+,y1         ;       its mask
    and y1,b  x:(r3)+,y1    ;       y1 = alpha
    move x:(r3)+,y0         ;       the last value
    move b1,x:(r3-$1)
    not b
    and y0,b                ;       negative: an edge
    mpy y1,x1,a ifmi        ;       the phase times alpha
    move a1,x:(r3-$4)       ;       the phase
    move a1,b
; --- feedback: p = the phase + the last output / 4 * Feedback
    move x:(r3)+,x1
    move x:(r3)+,y1
    mpy y1,x1,a
    asr #$2,a,a
    add b,a
    move a1,x0              ;       x0 = p, -1..1 one cycle
; --- the sine: s = 4 p (1 - |p|), s += 0.225 (s |s| - s)
    move x0,a
    abs a  x:(r3)+,b        ;       b = 1
    sub a,b                 ;       1 - |p|
    move b,y0
    mpy y0,x0,a
    asl #$2,a,a             ;       s
    move a,x0
    abs a
    move a,y0
    mpy y0,x0,a             ;       s |s|
    move x0,b
    sub b,a  x:(r3)+,y1     ;       y1 = 0.225
    move a,x1
    mpy y1,x1,a
    add x0,a
    move a,x:(r3-$3)        ;       the last output, at full scale
    asr #$2,a,b             ;       an oscillator's level: a quarter of the word
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
