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
; A rising edge at Strike starts the attack: the envelope rises by r a sample, from where it is, to 1 (0 to 1 in 2 ms,
; Strike's attack, a vactrol's few milliseconds; until 2026-12-16 it was 1 in one sample, a click on every strike),
; then it falls by Decay's gain every sample: a struck note opens all the way and comes down through the folds and the
; VCA into silence. One state S holds both, as Strike's (modules/strike/strike.asm): above 0 the attack, -1 at the
; top, below 0 the fall, 0 at rest; E = |S|.
; Mode 1 wraps where it folds: what goes past the top comes back from the bottom, its jumps sharp.
; The fold, the rounding, the wrap, the DC blocker and the level are the library's (lib/foldcore.asm,
; fold_core and wrap_core), shared with Fold. Mode's word is the entry's address (build.py), so the
; call is `jsr (r1)` and no test of Mode.
; Fold, Symm and Out glide: each knob writes a word of its own, and the word the code uses moves 1/512
; of the way to it each sample (5 ms at 96 kHz), so a knob step does not jump the wave (a tick a step,
; heard on the Key). Fold's and Symm's knob words are the value / 512 (build.py), so their glide is
; s + K / 512 - s / 512, an add and a mac; Out's is the value itself, a sub, a shift and an add (its scale
; does not divide by 512). t and the level g are held to 1 by moves to a register (the data ALU's
; limiter), not by compares.
; Cycles: no branch (a branch is 4 cycles, and the module is charged its dearest way through). The
; strike, the fold's start at 0.3 and the hold are conditional instructions (`ifgt`...), which run or do
; not in one cycle; the CV below 0 is taken out without a test (CV + |CV| is twice the CV above 0). Every
; word but five (Strike in word 0, the CV, t's limit, g x with 3/8, Symm's knob) is read in the parallel
; move of an instruction that computes (a move of its own is a cycle, one beside an operation none), so
; the X words lie in the order the code meets them and the states in Y, where r4 can wait on a state
; while r3 goes on:
; X (18 words): [0] Strike's last value (the LED's word), [1] r, the attack's step, [2] Decay's gain a sample,
; [3] 1/512, [4] Fold's knob / 512, [5] CV amt, [6] -0.3, [7] 5/6 (t * 4 * 5/6 = t / 0.3), [8] 5/7
; ((t - 0.3) * 2 * 5/7 = (t - 0.3) / 0.7), [9] 3/8 (the top, 3, over 8), [10] Mode: the library's entry,
; [11] Symm amt, [12] Symm's knob / 512, [13] Out's knob, [14] 1, [15-17] the library's: -1, 1/3, the DC
; blocker's factor. Fold's knob, CV amt and Symm amt are fractions (value / 128), Symm o / 16 (value /
; 512), Out a fraction scaled to the stock oscillators' level (build.py).
; Y (5 words): [0] S, the envelope's state, [1] Fold (gliding), [2] Symm (gliding), [3] Out (gliding), [4] the DC
; blocker's state.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 88 -> 86 cycles on the chip's dearest way (71 as
; G1-Emu counts). A comment's part about a word that moved may stand a line off. The attack (2026-12-16): 76, 90 on
; the chip.

    move x:$0,x1                    ; @in2  x1 = Strike
; --- a strike (Strike above 0, and not above 0 a sample ago) starts the attack: S, the envelope's state, above 0
; rises by r a sample to 1, then it is -1 and falls by Decay's gain a sample (below 0); E = |S|
    tfr x1,b x:(r3),a y:(r4),y0     ;       b = Strike; a = its last value; y0 = S
    tst a x1,x:(r3)+ y:(r4),a       ;       Strike kept; a = S
    clr b ifgt                      ;       it was high already: no strike
    tst b x:(r3)+,x0                ;       a strike?; x0 = r
    abs a ifgt                      ;       a strike: |S|, the envelope where it is
    add x0,a ifgt                   ;       and r: S above 0, an attack
    tst a x:(r3)+,x1                ;       S; x1 = Decay's gain
    add x0,a ifgt.u                 ;       above 0, the attack: S + r
    neg a ifes                      ;       past 1: -1, the top; the decay starts there
    mpy x1,y0,a iflt                ;       below 0, the decay: S times Decay's gain
    move x:$0,y1                    ; @in0  y1 = CV
; --- CV * 4, 0 for a CV below 0; E
    tfr y1,b a,y:(r4)+              ;       b = CV; S kept
    abs a x:(r3)+,x1                ;       a = E; x1 = 1/512
    abs b
    add y1,b a,x0                   ;       CV + |CV|; x0 = E, at most 1 (the limiter)
    asl b x:(r3)+,a y:(r4),y0       ;   CV * 4, or 0; a = Fold's knob / 512; y0 = Fold
; --- Fold glides: g += (knob - g) / 512; t = Fold + CV amt * CV * 4 + the envelope, at most 1
    add y0,a b,y1           ;       y1 = CV * 4, at most 1 (the limiter)
    mac -x1,y0,a x:(r3)+,y0 ;       a = Fold, a sample on; y0 = CV amt
    mac y1,y0,a x:(r3)+,b a,y:(r4)+ ;   Fold + CV amt * CV * 4; Fold kept; b = -0.3
    add x0,a x:(r3)+,x0     ;       and the envelope; x0 = 5/6
    move a,y0               ;       y0 = t, at most 1 (the limiter)
; --- the level g = t / 0.3, at most 1; the fold f = (t - 0.3) / 0.7, at least 0
    mpy y0,x0,a x:(r3)+,x0  ;       t * 5/6; x0 = 5/7
    add y0,b x:$0,y0        ; @in1  t - 0.3; y0 = In
    clr b iflt              ;       below 0.3: no fold
    asl a                   ;       y1 = t - 0.3
    asl a b,y1              ;       t / 0.3
    mpy x0,y1,b             ;       (t - 0.3) * 5/7
    asl b a,y1              ;       f; y1 = g, at most 1 (the limiter)
; --- y = g x (1 + 15 f)
    mpy y1,y0,a b,x0        ;       g x; x0 = f, at most 1
    move x:(r3)+,b a,y0     ;       y0 = g x; b = 3/8
    mpy y0,x0,a x:(r3)+,r1  ;       f g x; r1 = Mode's entry
    asl #$3,b,b             ;       b = 3
    asl #$4,a,a             ;       16 f g x
    mac -y0,x0,a x:$0,x0    ; @in3  15 f g x; x0 = Symm CV
    add y0,a x:(r3)+,y1     ;       g x (1 + 15 f); y1 = Symm amt
; --- past the last fold: held to -3..3
    neg b iflt              ;       b = 3 with y's sign
    cmpm b,a y:(r4),y0      ;       y0 = Symm
    tfr b,a ifgt            ;       |y| above 3: y = 3 with its sign
; --- Symm glides as Fold; the offset o = 16 (Symm + Symm amt * Symm CV), after the hold, so it turns
; the wave through a whole period of the fold however hard it is driven
    move x:(r3)+,b          ;       b = Symm's knob / 512
    add y0,b
    mac -x1,y0,b            ;       b = Symm, a sample on
    mac x0,y1,b b,y:(r4)+   ;       o / 16; Symm kept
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
