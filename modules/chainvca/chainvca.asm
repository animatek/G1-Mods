; ChainVCA (G1-Mods, frame8's variant 46): a VCA as a link of a chain mixer.
;   inputs 0 In, 1 CV, 2 Chain        output 0 Out
;   parameters 0 Offset, 1 CV amt, 2 Slew
; Audio rate. Out = Chain + In * g, where g glides to t = Offset + 4 * CV amt * CV, held to 0..1: the
; G1's logic high and a full unipolar control signal are both 0.25, so a gate and an envelope open it fully
; at CV amt 127, and no mode is needed; a CV below 0 closes it. A chain of them is a mixer with a VCA a
; channel: four chains of four a 4 x 4 VCA matrix, and gates from a Counter8, Bits or Turing into the CVs a
; sequential switch matrix. g moves k of the way to t each sample (g += k (t - g)); Slew sets k from 1
; (none) to 2^-15.9 (about 0.6 s), so a gate does not click and a knob step does not jump.
; X (3 words), in the order the code meets them: [0] Offset (value / 128), [1] CV amt (value / 128),
; [2] k. Y (1 word): [0] g, gliding.
; Word 0 runs in the previous module's nop slot (no a or b); no branch.

    move x:$0,y1            ; @in1  y1 = CV
    move x:(r3)+,a          ;       a = Offset
    move x:(r3)+,x1         ;       x1 = CV amt
    mpy y1,x1,b x:(r3)+,x0  ;       b = CV amt * CV; x0 = k
    asl #$2,b,b             ;       4 CV amt CV
    add b,a y:(r4),y0       ;       a = t; y0 = g
    tst a
    clr a iflt              ;       below 0: closed
    tfr y0,b                ;       b = g
    move a,x1               ;       x1 = t, at most 1 (the limiter)
    mac x1,x0,b             ;       g + k t
    mac -y0,x0,b x:$0,x1    ; @in0  b = g + k (t - g); x1 = In
    move x:$0,a             ; @in2  a = Chain
    move b,y0               ;       y0 = g, a sample on
    mac x1,y0,a b,y:(r4)+   ;       a = Chain + In g; g kept
    nop                     ;       the next module's word 0 goes here
    move a,x:$0             ; @out0 Out
