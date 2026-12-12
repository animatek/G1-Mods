; Fold (G1-Mods type 119): a wavefolder, Serge-style.
;   inputs 0 CV, 1 In        output 0 Out
;   parameters 0 Fold, 1 Symm, 2 CV amt, 3 Out, 4 Mode (0 fold, 1 wrap)
; Audio rate. In is driven by 1 + 15 f, where f = Fold + CV amt * CV * 4, held to 0..1 (a
; control signal below 0 counts as 0); Symm / 2 is added, for even harmonics; the result is
; folded once into -1..1 (tri(y) = 2 |((y + 1) / 2) mod 2| - 1, the wrap done by taking the
; accumulator's low 24 bits), its tips rounded (1.5 y - 0.5 y^3), and a one-pole DC blocker
; (about 30 Hz) takes out what Symm adds. Mode 1 wraps instead of folding: what goes past the top
; comes back from the bottom ((y + 1) mod 2 - 1, the low 24 bits alone), its jumps left sharp.
; The fold, the rounding, the wrap and the DC blocker are the library's (lib/foldcore.asm, fold_core
; and wrap_core), shared with StrikeFold.
; X data (10 words): [0] Fold, [1] Symm, [2] CV amt, [3] Out (fractions, written by their
; routines), [4-8] the library's five words: 1 ($7FFFFF), 1/3, the DC blocker's factor, its
; state, a word of the library's, [9] 11, [10] Mode.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

    move x:$0,y1            ; @in0  y1 = CV
    move y1,b
    asl #$2,b,b             ;       CV * 4
    tst b
    clr b iflt              ;       below 0: 0
    move b,y1
    move x:(r3+$2),x1       ;       x1 = CV amt
    mpy y1,x1,a
    move x:(r3),b           ;       b = Fold
    add a,b
    move x:(r3+$4),x1       ;       x1 = 1
    cmp x1,b
    ble fok
    move x1,b               ;       f at most 1
fok:
    move b,y1               ;       y1 = f
    move x:$0,x0            ; @in1  x0 = In
    mpy x0,y1,a             ;       f x
    tfr a,b
    asl #$4,a,a             ;       16 f x
    sub b,a                 ;       15 f x
    add x0,a                ;       x (1 + 15 f)
    move x:(r3+$1),b        ;       Symm
    asr b
    add b,a                 ;       y
; --- the fold, the rounded tips, the DC blocker: the library; or the wrap
    lua (r3+$4),r2          ;       its five words
    move x:(r3+$a),b        ;       Mode
    tst b
    beq fold
    jsr wrap_core           ;       a = y -> b
    bra level
fold:
    jsr fold_core           ;       a = y -> b
; --- the level
level:
    move b,x0
    move x:(r3+$3),y1       ;       Out
    mpy x0,y1,b
    move r3,a
    move x:(r3+$9),x0
    add x0,a
    move a1,r3              ;       r3 -> past the data
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
