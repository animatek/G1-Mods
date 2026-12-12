; The folders' DSP library (tools/g1rom.py, "DSP libraries"): what Fold and StrikeFold have in
; common, once in each DSP and not once in every instance of every voice.
; A caller hands r2, pointing at five X words of its own, in this order:
;   [0] 1 ($7FFFFF)   [1] 1/3   [2] the DC blocker's factor   [3] its state   [4] a word to use
; No a or b is kept; x0, x1, y0, y1 are used.

; Two entries, fold_core and wrap_core, that end in the same DC blocker.

; fold_core: a = the driven sample y, as large as it comes -> b = y folded once into -1..1
; (tri(y) = 2 |((y + 1) / 2) mod 2| - 1, the wrap done by taking the accumulator's low 24 bits),
; its tips rounded (1.5 y - 0.5 y^3), and its DC taken out (s += (y - s) k, out = y - s).
    move x:(r2),x1          ; @fold_core  x1 = 1
    add x1,a                ;       y + 1
    asr a                   ;       / 2
    move a1,x0              ;       mod 2
    move x0,a
    abs a
    asl a
    sub x1,a                ;       2 |u| - 1
    move a,x0
    mpy x0,x0,b
    move b,y0
    mpy y0,x0,b             ;       y^3
    move b,x1
    move x:(r2+$1),y1       ;       1/3
    mpy y1,x1,b
    sub b,a                 ;       y - y^3 / 3
    tfr a,b
    asr b
    add b,a                 ;       * 1.5
dcblock:
    move x:(r2+$3),b        ;       s
    move a,x:(r2+$4)        ;       y
    sub b,a
    move a,x0
    move x:(r2+$2),y1       ;       k
    mpy x0,y1,a
    add b,a                 ;       the new s
    move x:(r2+$4),b
    move a,x:(r2+$3)
    sub a,b                 ;       y - s
    rts

; wrap_core: a = the driven sample y -> b = y wrapped into -1..1 (what goes past the top comes back from the
; bottom: (y + 1) mod 2 - 1, which is the accumulator's low 24 bits), its jumps left sharp, its DC taken out
; as fold_core's.
    move a1,x0              ; @wrap_core  y mod 2, -1..1
    move x0,a
    bra dcblock
