; StrikeFold (G1-Mods, frame8's variant 3): a wavefolder with a VCA below it and a Strike input,
; after the Make Noise DPO's Fold.
;   inputs 0 CV, 1 In, 2 Strike, 3 Symm CV        output 0 Out
;   parameters 0 Fold, 1 Symm, 2 CV amt, 3 Out, 4 Decay, 5 Mode (0 fold, 1 wrap), 6 Symm amt
; Audio rate. One amount t runs the whole module: Fold + CV amt * CV * 4 + the strike's envelope,
; held to 0..1.
; - The first 0.3 of t is a VCA: the level g = t / 0.3, no fold. At 0 the module is silent.
; - From 0.3 on it folds: f = (t - 0.3) / 0.7, and In is driven by 1 + 15 f, as Fold's.
; - Past the last fold it saturates: the driven sample is held to -3..3, where the folded wave
;   stays at its peak, so the top of the range flattens the wave and does not fold it further
;   (an oscillator's level reaches 3 at t = 0.81).
; - Then an offset o is added, Symm's (0 to 4: a whole period of the fold) and Symm CV's by Symm amt (both
;   ways, up to 4 either way: an LFO's full swing at 127), so it moves the wave through every phase of the
;   fold and back, after the hold so that the flattened top moves with it.
; A rising edge at Strike sets the envelope to 1, and it falls by Decay's gain every sample: a
; struck note opens all the way and comes down through the folds and the VCA into silence.
; Mode 1 wraps where it folds: what goes past the top comes back from the bottom, its jumps sharp.
; The fold, the rounding, the wrap and the DC blocker are the library's (lib/foldcore.asm, fold_core
; and wrap_core), shared with Fold.
; Fold, Symm and Out glide: each knob writes a word of its own, and the word the code uses moves 1/512
; of the way to it each sample (5 ms at 96 kHz), so a knob step does not jump the wave (a tick a step,
; heard on the Key). t and the level g are held to 1 by moves to a register (the data ALU's limiter),
; not by compares.
; X data (21 words), in the order the code meets them; r3 walks through them:
; [0] Strike's last value, [1] Decay's gain a sample, [2] the envelope, [3] Fold's knob, [4] Fold
; (gliding), [5] CV amt, [6] 5/6 (t * 4 * 5/6 = t / 0.3), [7] 0.3, [8] 5/7 ((t - 0.3) * 2 * 5/7 =
; (t - 0.3) / 0.7), [9] 3/8 (the top, 3, over 8), [10] Symm's knob, [11] Symm (gliding), [12] Symm amt,
; [13] Mode, [14-18] the library's five words: 1 ($7FFFFF), 1/3, the DC blocker's factor, its state, a
; word of the library's, [19] Out's knob, [20] Out (gliding). Fold, CV amt and Symm amt are fractions
; (value / 128), Symm o / 16 (value / 512), Out a fraction scaled to the stock oscillators' level
; (build.py), Mode 0 or 1.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

    move x:$0,y1            ; @in2  y1 = Strike
    move x:(r3),a           ;       a = its last value
    move y1,x:(r3)+
    tst a
    bgt nostrike            ;       Strike was high already
    tfr y1,a
    tst a
    ble nostrike            ;       Strike is low
    move x:(r3+$d),x0       ;       a strike: the envelope to 1 (the library's 1)
    move x0,x:(r3+$1)
nostrike:
    move x:(r3)+,y0         ;       Decay's gain
    move x:(r3),x0          ;       x0 = the envelope
    mpy y0,x0,a
    move a,x:(r3)+          ;       the envelope, a sample later
; --- Fold glides: g += (knob - g) / 512
    move x:(r3)+,a          ;       Fold's knob
    move x:(r3),y0          ;       Fold
    sub y0,a
    asr #$9,a,a
    add y0,a                ;       a = Fold, a sample on
; --- t = Fold + CV amt * CV * 4 + the envelope, 0..1
    move x:$0,y1            ; @in0  y1 = CV
    tfr y1,b a,x:(r3)+      ;       b = CV; Fold kept
    asl #$2,b,b             ;       CV * 4
    tst b
    clr b iflt              ;       below 0: 0
    move b,y1
    move x:(r3)+,x1         ;       x1 = CV amt
    mac y1,x1,a             ;       Fold + CV amt * CV * 4
    add x0,a                ;       and the envelope
    move a,x0               ;       x0 = t, at most 1 (the limiter)
    tfr x0,b x:(r3)+,y0     ;       b = t; y0 = 5/6
; --- the level g = t / 0.3, at most 1
    mpy y0,x0,a x:(r3)+,y0  ;       y0 = 0.3
    asl #$2,a,a             ;       t / 0.3
    move a,y1               ;       y1 = g, at most 1 (the limiter)
; --- the fold f = (t - 0.3) / 0.7, at least 0
    sub y0,b x:(r3)+,y0     ;       t - 0.3; y0 = 5/7
    tst b
    clr b iflt
    move b,x0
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
; --- past the last fold: held to -3..3
    tfr a,b
    abs b x:(r3)+,x0        ;       x0 = 3/8
    asr #$3,b,b             ;       |y| / 8
    cmp x0,b
    ble inside
    move x0,b
    asl #$3,b,b             ;       3
    tst a
    neg b iflt              ;       with y's sign
    tfr b,a
inside:
; --- Symm glides as Fold; the offset o = 16 (Symm + Symm amt * Symm CV), after the hold, so it turns
; the wave through a whole period of the fold however hard it is driven
    move x:(r3)+,b          ;       Symm's knob
    move x:(r3),y0          ;       Symm
    sub y0,b
    asr #$9,b,b
    add y0,b                ;       b = Symm, a sample on
    move x:$0,y1            ; @in3  y1 = Symm CV
    move b,x:(r3)+          ;       Symm kept
    move x:(r3)+,x1         ;       x1 = Symm amt
    mac y1,x1,b             ;       o / 16
    asl #$4,b,b             ;       o
    add b,a x:(r3)+,b       ;       y; b = Mode
; --- the fold, the rounded tips, the DC blocker: the library; or the wrap
    move r3,r2              ;       the library's five words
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
