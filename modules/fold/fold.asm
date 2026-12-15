; Fold (G1-Mods, frame8's variant 1): a wavefolder, Serge-style.
;   inputs 0 CV, 1 In, 2 Symm CV        output 0 Out
;   parameters 0 Fold, 1 Symm, 2 CV amt, 3 Out, 4 Mode (0 fold, 1 wrap), 5 Symm amt
; Audio rate. In is driven by 1 + 15 f, where f = Fold + CV amt * CV * 4, held to 0..1 (a
; control signal below 0 counts as 0); an offset o is added, Symm's (0 to 4: a whole period of the
; fold, so it turns the wave through every phase of the fold and back) and Symm CV's by Symm amt (both
; ways, up to 4 either way: an LFO's full swing at 127); the result is folded once into -1..1 (tri(y) = 2 |((y + 1) / 2) mod 2| - 1, the wrap done by taking the
; accumulator's middle 24 bits), its tips rounded (1.5 y - 0.5 y^3), and a one-pole DC blocker
; (about 30 Hz) takes out what Symm adds. Mode 1 wraps instead of folding: what goes past the top
; comes back from the bottom ((y + 1) mod 2 - 1, the middle 24 bits alone), its jumps left sharp.
; The fold, the rounding, the wrap, the DC blocker and the level are the library's (lib/foldcore.asm,
; fold_core and wrap_core), shared with StrikeFold. Mode's word is the entry's address (build.py), so
; the call is `jsr (r1)` and no test of Mode.
; Fold, Symm and Out glide: each knob writes a word of its own, and the word the code uses moves 1/512
; of the way to it each sample (5 ms at 96 kHz), so a knob step does not jump the wave (a tick a step,
; heard on the Key). Fold's and Symm's knob words are the value / 512 (build.py), so their glide is
; s + K / 512 - s / 512, an add and a mac; Out's is the value itself, a sub, a shift and an add (its scale
; does not divide by 512). f is held to 1 by the move to x1 (the data ALU's limiter), not by a compare;
; the CV below 0 is taken out without a test (CV + |CV| is twice the CV above 0).
; Cycles: every word but two (word 0's CV; Symm, beside f's limit) is read in the parallel move of an
; instruction that computes (a move of its own is a cycle, one beside an operation none), so the X words
; lie in the order the code meets them and the three glides' states in Y, where r4 can wait on a state
; while r3 goes on:
; X (11 words): [0] Fold's knob / 512, [1] 1/512, [2] CV amt, [3] Mode: the library's entry, [4] Symm's
; knob / 512, [5] Symm amt, [6] Out's knob, [7] 1 ($7FFFFF), [8-10] the library's: -1, 1/3, the DC
; blocker's factor. Fold's knob, CV amt and Symm amt are fractions (value / 128), Symm o / 16 (value / 512), Out
; a fraction scaled to the stock oscillators' level (build.py).
; Y (4 words): [0] Fold (gliding), [1] Symm (gliding), [2] Out (gliding), [3] the DC blocker's state.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

    move x:$0,y1            ; @in0  y1 = CV
    tfr y1,b x:(r3)+,a y:(r4),y0    ;   b = CV; a = Fold's knob / 512; y0 = Fold
; --- CV * 4, 0 for a CV below 0
    abs b x:(r3)+,x0        ;       x0 = 1/512
    add y1,b x:(r3)+,x1     ;       CV + |CV|; x1 = CV amt
    asl b x:(r3)+,r1        ;       CV * 4, or 0; r1 = Mode's entry
; --- Fold glides: g += (knob - g) / 512; f = Fold + CV amt * CV * 4, at most 1
    add y0,a b,y1           ;       y1 = CV * 4, at most 1 (the limiter)
    mac -y0,x0,a x:$0,y0    ; @in1  a = Fold, a sample on; y0 = In
    mac y1,x1,a x:(r3)+,b a,y:(r4)+ ;   f; Fold kept; b = Symm's knob / 512
    move a,x1 y:(r4),y1     ;       x1 = f, at most 1 (the limiter); y1 = Symm
; --- x (1 + 15 f)
    mpy x1,y0,a             ;       f x
    asl #$4,a,a             ;       16 f x
    mac -x1,y0,a x:(r3)+,x1 ;       15 f x; x1 = Symm amt
    add y0,a x:$0,y0        ; @in2  x (1 + 15 f); y0 = Symm CV
; --- Symm glides as Fold; the offset o = 16 (Symm + Symm amt * Symm CV)
    add y1,b
    mac -x0,y1,b            ;       b = Symm, a sample on
    mac x1,y0,b b,y:(r4)+   ;       o / 16; Symm kept
    asl #$4,b,b             ;       o
    add b,a x:(r3)+,b y:(r4),y0     ;   y; b = Out's knob; y0 = Out
; --- Out glides (the library keeps it and multiplies)
    sub y0,b x:(r3)+,y1     ;       y1 = 1
    asr #$9,b,b
    add y0,b                ;       b = Out, a sample on
; --- the fold or the wrap, the DC blocker, the level: the library (a = y, b = Out -> b)
    jsr (r1)                ;       @to fold_core wrap_core
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
