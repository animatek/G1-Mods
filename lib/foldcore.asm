; The folders' DSP library (tools/g1rom.py, "DSP libraries"): what Fold and StrikeFold have in
; common, once in each DSP and not once in every instance of every voice.
; Two entries, fold_core and wrap_core, that end in the same DC blocker and the caller's level. A caller
; comes with (`jsr (r1)`, r1 the entry its Mode word holds):
;   a   the driven sample y, as large as it comes
;   b   Out as it is this sample (the caller's glide, not yet kept)
;   y1  1 ($7FFFFF)
;   r3  at the library's three X words: [0] -1 ($800001), [1] 1/3, [2] the DC blocker's factor
;   r4  at two Y words: [0] the caller's Out (kept here: b's 24 bits), [1] the DC blocker's state
; and gets b = the folded (or wrapped) sample, its DC out, times Out; r3 and r4 past those words.
; No register is kept: x0, x1, y0, y1, a, b are used. Nothing is read through a displacement: the words
; lie in the order the code meets them (a displaced move is 2 cycles, one in a parallel move none).

; fold_core: y folded once into -1..1 (tri(y) = 2 |((y + 1) / 2) mod 2| - 1, the wrap done by taking the
; accumulator's middle 24 bits alone), its tips rounded (1.5 y - 0.5 y^3), and its DC taken out
; (s += (y - s) k, out = y - s).
    add y1,a b,x1 b,y:(r4)+ ; @fold_core  y + 1; x1 = Out, kept
    asr a x:(r3)+,b         ;       / 2; b = -1
    move a1,a               ;       mod 2
    abs a
    addl b,a x:(r3)+,y1     ;       2 |u| - 1; y1 = 1/3
    move a,x0
    mpy x0,x0,b
    move b,y0
    mpy y0,x0,b             ;       y^3
    move b,y0
    mac -y1,y0,a x:(r3)+,y1 ;       y - y^3 / 3; y1 = k
    tfr a,b
    addr b,a y:(r4),b       ;       * 1.5 (a / 2 + a); b = s
dcblock:
    sub b,a a,y0            ;       y - s; y0 = y (24 bits)
    move a,x0
    mac x0,y1,b             ;       the new s = s + (y - s) k
    tfr y0,a b,y:(r4)+      ;       a = y; s kept
    sub b,a                 ;       y - s
    move a,x0
    mpy x1,x0,b             ;       times Out
    rts

; wrap_core: y wrapped into -1..1 (what goes past the top comes back from the bottom: (y + 1) mod 2 - 1,
; which is the accumulator's middle 24 bits), its jumps left sharp, its DC taken out as fold_core's.
    move b,x1 b,y:(r4)+     ; @wrap_core  x1 = Out, kept
    move a1,a               ;       y mod 2, -1..1
    move x:(r3)+,y1         ;       (-1, not used)
    move x:(r3)+,y1         ;       (1/3, not used)
    move x:(r3)+,y1         ;       y1 = k
    move y:(r4),b           ;       b = s
    bra dcblock
