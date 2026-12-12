; StrikeFold (G1-Mods, frame8's variant 3): a wavefolder with a VCA below it and a Strike input,
; after the Make Noise DPO's Fold.
;   inputs 0 CV, 1 In, 2 Strike        output 0 Out
;   parameters 0 Fold, 1 Symm, 2 CV amt, 3 Out, 4 Decay, 5 Mode (0 fold, 1 wrap)
; Audio rate. One amount t runs the whole module: Fold + CV amt * CV * 4 + the strike's envelope,
; held to 0..1.
; - The first 0.3 of t is a VCA: the level g = t / 0.3, no fold. At 0 the module is silent.
; - From 0.3 on it folds: f = (t - 0.3) / 0.7, and In is driven by 1 + 15 f, as Fold's.
; - Past the last fold it saturates: the driven sample is held to -3..3, where the folded wave
;   stays at its peak, so the top of the range flattens the wave and does not fold it further
;   (an oscillator's level reaches 3 at t = 0.81).
; A rising edge at Strike sets the envelope to 1, and it falls by Decay's gain every sample: a
; struck note opens all the way and comes down through the folds and the VCA into silence.
; Mode 1 wraps where it folds: what goes past the top comes back from the bottom, its jumps sharp.
; The fold, the rounding, the wrap and the DC blocker are the library's (lib/foldcore.asm, fold_core
; and wrap_core), shared with Fold.
; X data (17 words): [0] Fold, [1] Symm, [2] CV amt, [3] Out, [4] Decay's gain a sample (written
; by their routines), [5-9] the library's five words: 1 ($7FFFFF), 1/3, the DC blocker's factor,
; its state, a word of the library's, [10] the envelope, [11] Strike's last value, [12] 5/6
; (t * 4 * 5/6 = t / 0.3), [13] 0.3, [14] 5/7 ((t - 0.3) * 2 * 5/7 = (t - 0.3) / 0.7), [15] 3/8
; (the top, 3, over 8), [16] 18, [17] Mode.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

    move x:$0,y1            ; @in2  y1 = Strike
    move x:(r3+$b),a        ;       a = its last value
    move y1,x:(r3+$b)
    tst a
    bgt nostrike            ;       Strike was high already
    tfr y1,a
    tst a
    ble nostrike            ;       Strike is low
    move x:(r3+$5),x0       ;       a strike: the envelope to 1
    move x0,x:(r3+$a)
nostrike:
    move x:(r3+$a),x0       ;       x0 = the envelope
    move x:(r3+$4),y0       ;       Decay's gain
    mpy y0,x0,a
    move a,x:(r3+$a)        ;       the envelope, a sample later
; --- t = Fold + CV amt * CV * 4 + the envelope, 0..1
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
    add x0,b                ;       and the envelope
    move x:(r3+$5),x1       ;       x1 = 1
    cmp x1,b
    ble tok
    move x1,b               ;       t at most 1
tok:
; --- the level g = t / 0.3, at most 1
    move b,x0               ;       x0 = t
    move x:(r3+$c),y0       ;       5/6
    mpy y0,x0,a
    asl #$2,a,a             ;       t / 0.3
    cmp x1,a
    ble gok
    move x1,a
gok:
    move a,y1               ;       y1 = g
; --- the fold f = (t - 0.3) / 0.7, at least 0
    move x:(r3+$d),a        ;       0.3
    sub a,b                 ;       t - 0.3
    tst b
    clr b iflt
    move b,x0
    move x:(r3+$e),y0       ;       5/7
    mpy y0,x0,b
    asl b
    move b,x1               ;       x1 = f
; --- y = g x (1 + 15 f) + Symm / 2
    move x:$0,x0            ; @in1  x0 = In
    mpy x0,y1,a             ;       g x
    move a,x0
    mpy x1,x0,a             ;       f g x
    tfr a,b
    asl #$4,a,a             ;       16 f g x
    sub b,a                 ;       15 f g x
    add x0,a                ;       g x (1 + 15 f)
    move x:(r3+$1),b        ;       Symm
    asr b
    add b,a                 ;       y
; --- past the last fold: y held to -3..3
    tfr a,b
    abs b
    asr #$3,b,b             ;       |y| / 8
    move x:(r3+$f),x0       ;       3/8
    cmp x0,b
    ble inside
    move x0,b
    asl #$3,b,b             ;       3
    tst a
    neg b iflt              ;       with y's sign
    tfr b,a
inside:
; --- the fold, the rounded tips, the DC blocker: the library; or the wrap
    lua (r3+$5),r2          ;       its five words
    move x:(r3+$11),b       ;       Mode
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
    move x:(r3+$10),x0
    add x0,a
    move a1,r3              ;       r3 -> past the data
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
