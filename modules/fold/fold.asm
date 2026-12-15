; Fold (G1-Mods type 119): a wavefolder, Serge-style.
;   inputs 0 CV, 1 In, 2 Symm CV        output 0 Out
;   parameters 0 Fold, 1 Symm, 2 CV amt, 3 Out, 4 Mode (0 fold, 1 wrap), 5 Symm amt
; Audio rate. In is driven by 1 + 15 f, where f = Fold + CV amt * CV * 4, held to 0..1 (a
; control signal below 0 counts as 0); an offset o is added, Symm's (0 to 4: a whole period of the
; fold, so it turns the wave through every phase of the fold and back) and Symm CV's by Symm amt (both
; ways, up to 4 either way: an LFO's full swing at 127); the result is folded once into -1..1 (tri(y) = 2 |((y + 1) / 2) mod 2| - 1, the wrap done by taking the
; accumulator's low 24 bits), its tips rounded (1.5 y - 0.5 y^3), and a one-pole DC blocker
; (about 30 Hz) takes out what Symm adds. Mode 1 wraps instead of folding: what goes past the top
; comes back from the bottom ((y + 1) mod 2 - 1, the low 24 bits alone), its jumps left sharp.
; The fold, the rounding, the wrap and the DC blocker are the library's (lib/foldcore.asm, fold_core
; and wrap_core), shared with StrikeFold.
; Fold, Symm and Out glide: each knob writes a word of its own, and the word the code uses moves 1/512
; of the way to it each sample (5 ms at 96 kHz), so a knob step does not jump the wave (a tick a step,
; heard on the Key). f is held to 1 by the move to y1 (the data ALU's limiter), not by a compare.
; X data (14 words), in the order the code meets them; r3 walks through them:
; [0] Fold's knob, [1] Fold (gliding), [2] CV amt, [3] Symm's knob, [4] Symm (gliding), [5] Symm amt,
; [6] Mode, [7-11] the library's five words: 1 ($7FFFFF), 1/3, the DC blocker's factor, its state, a word
; of the library's, [12] Out's knob, [13] Out (gliding). Fold, CV amt and Symm amt are fractions
; (value / 128), Symm o / 16 (value / 512), Out a fraction scaled to the stock oscillators' level
; (build.py), Mode 0 or 1.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

    move x:$0,y1            ; @in0  y1 = CV
; --- Fold glides: g += (knob - g) / 512
    move x:(r3)+,a          ;       Fold's knob
    move x:(r3),x0          ;       Fold
    sub x0,a
    asr #$9,a,a
    add x0,a                ;       a = Fold, a sample on
    tfr y1,b a,x:(r3)+      ;       b = CV; Fold kept
; --- f = Fold + CV amt * CV * 4, 0..1
    asl #$2,b,b             ;       CV * 4
    tst b
    clr b iflt              ;       below 0: 0
    move b,y1
    move x:(r3)+,x1         ;       x1 = CV amt
    mac y1,x1,a             ;       Fold + CV amt * CV * 4
    move a,y1               ;       y1 = f, at most 1 (the limiter)
    move x:$0,x0            ; @in1  x0 = In
    mpy x0,y1,a             ;       f x
    tfr a,b
    asl #$4,a,a             ;       16 f x
    sub b,a                 ;       15 f x
    add x0,a x:(r3)+,b      ;       x (1 + 15 f); b = Symm's knob
; --- Symm glides as Fold; the offset o = 16 (Symm + Symm amt * Symm CV)
    move x:(r3),y0          ;       Symm
    sub y0,b
    asr #$9,b,b
    add y0,b                ;       b = Symm, a sample on
    move x:$0,y1            ; @in2  y1 = Symm CV
    move b,x:(r3)+          ;       Symm kept
    move x:(r3)+,x1         ;       x1 = Symm amt
    mac y1,x1,b             ;       o / 16
    asl #$4,b,b             ;       o
    add b,a x:(r3)+,b       ;       y; b = Mode
; --- the fold, the rounded tips, the DC blocker: the library; or the wrap
    move r3,r2              ;       its five words
    tst b
    beq fold
    jsr wrap_core           ;       a = y -> b
    bra level
fold:
    jsr fold_core           ;       a = y -> b
; --- the level, Out gliding as Fold
level:
    lua (r3+$5),r3          ;       r3 -> Out's knob
    move x:(r3)+,a          ;       Out's knob
    move x:(r3),y1          ;       Out
    sub y1,a
    asr #$9,a,a
    add y1,a
    move a,x:(r3)+ a,y1     ;       y1 = Out, kept; r3 -> past the data
    move b,x0
    mpy x0,y1,b
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
