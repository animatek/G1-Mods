; TZFM (G1-Mods, frame8's variant 2): a through-zero FM oscillator, a sine, with hard sync.
;   inputs 0 Master, 1 CV, 2 FM, 3 Sync        output 0 Out
;   parameters 0 Pitch, 1 Fine, 2 Index, 3 CV amt, 4 Feedback
; Audio rate. A slave oscillator: Master brings the master's increment (a MasterOsc's; E4's,
; 329.6 Hz, when nothing is plugged in), Pitch and Fine are a ratio to it (their routines send
; 2^((v - 64) / 12) as 8.16 and 2^((v - 64) / 1200) / 2, so the code only multiplies). FM is
; linear and goes through zero: the increment is inc (1 + 32 m), m = FM * (Index + CV amt * CV
; * 4) / 2, so it turns negative and the phase runs backwards. The phase is the whole word (one
; cycle, wrapping by itself). Sync: a rising edge there (the last value below 0, this one 0 or
; more) starts the cycle again (the phase 0); with nothing plugged in it reads 0 and has none.
; Feedback adds a quarter of the last output to the phase, a sine towards a saw. The sine is the
; parabola 4 p (1 - |p|), corrected by 0.225 (s |s| - s).
; X data (10 words), in the order the code reads them, each once through (r3)+, so r3 ends past
; them with no tail: [0] Pitch's ratio, [1] Fine's, [2] CV amt, [3] Index, [4] the phase,
; [5] Sync's last value, [6] Feedback, [7] the last output, at full scale, [8] 1 ($7FFFFF),
; [9] 0.225.
; Word 0 runs in the previous module's nop slot (no a or b); there are no branches.

    move x:$0,x0            ; @in0  x0 = the master's increment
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
; --- the phase, wrapping in a1; a rising edge at Sync starts it again
    add b,a
    move x:$0,b             ; @in3  Sync
    move x:(r3)+,y0         ;       its last value
    move b1,x:(r3-$1)
    not b
    and y0,b                ;       negative: an edge
    clr a ifmi
    move a1,x:(r3-$2)       ;       the phase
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
