; Strike (G1-Mods, frame8's variant 45): a VCA struck by a trigger, with the drive of a shaper as a second
; output, after the Make Noise DPO's Strike. StrikeFold's law without its folder (modules/strikefold).
;   inputs 0 In, 1 Trig, 2 CV, 3 Decay CV        outputs 0 Out, 1 Env
;   parameters 0 Decay, 1 Level, 2 CV amt, 3 Decay amt
; Audio rate. One amount t runs the module: Level + CV amt * CV * 4 + the strike's envelope, held to 0..1 (a
; CV below 0 counts as 0), StrikeFold's t with Level in Fold's place, to the bit:
; - Out = In * g, g = t / 0.3 held to 1: the first 0.3 of t is a VCA, from silence to full; above it Out stays
;   at In's level. StrikeFold's VCA, word for word.
; - Env = (t - 0.3) K, 0 below 0.3: what is left of t above the VCA, for a shaper's CV. K = 32 / (127 * 0.7),
;   so Env is StrikeFold's f = (t - 0.3) / 0.7 times 32/127: Fold's CV (CV * 4, then CV amt, whose 127 is
;   127/128) at CV amt 127 and Fold 0 drives In by 1 + 15 f, StrikeFold's drive (within a few of its last bits:
;   Fold's product is cut to 24 bits). Env's top is 0.252, a little above a full unipolar control signal.
; A rising edge at Trig (above 0, and not above 0 a sample ago) sets the envelope to 1, and every sample it is
; multiplied by m = d + u * 4L (held to 1), where d = 1 - L is Decay's gain (StrikeFold's, Osc String's law)
; and u = Decay amt * Decay CV: the CV scales the envelope's loss L by 1 - 4u, so a full unipolar CV at Decay
; amt 127 holds the strike as long as it lasts, half of it doubles the time and a full negative one halves it.
; With no Decay CV (or Decay amt 0) m is d and the envelope is StrikeFold's, word for word. 4L is the Decay
; knob's second word (build.py), so the DSP has no shift to make and no limit to keep: m >= d - 4L >= 0.375
; for a CV within -1..1.
; Level glides: its knob writes the value / 512, and the word the code uses moves 1/512 of the way to it each
; sample (5 ms at 96 kHz), s + K / 512 - s * 2^-9, an add and a `mac -s,#$9` (the product by 2^-9 is exact, as
; StrikeFold's by its 1/512 word), so a knob step does not tick.
; Cycles: 33 on the chip, its only way through, no stall (tools/dspstall.py): no branch, every word but
; three constants read in the parallel move of an instruction that computes (they fill the places where
; a move would wait for the instruction before), the two chains (the strike's envelope and Level) side by
; side in a and b. The states in Y; the envelope's word is written before Level's is read, so Level's
; glide comes after the envelope's next value.
; X (10 words): [0] Trig's last value (the LED's word), [1] 1 ($7FFFFF), [2] Decay amt, [3] 4L, [4] CV amt,
; [5] d, [6] Level's knob / 512, [7] 5/6 (t * 4 * 5/6 = t / 0.3), [8] K, [9] -0.3 K. Decay amt and CV amt
; are fractions (value / 128); d and 4L both come from Decay's knob.
; Y (2 words): [0] the envelope, [1] Level (gliding).
; Word 0 runs in the previous module's nop slot (no a or b); no branch.

    move x:$0,y1            ; @in1  y1 = Trig
; --- a strike (Trig above 0, and not above 0 a sample ago) sets the envelope to 1 (StrikeFold's five lines)
    tfr y1,b x:(r3),a       ;       b = Trig; a = its last value
    tst a y1,x:(r3)+        ;       Trig kept
    clr b ifgt              ;       it was high already: no strike
    tst b x:(r3)+,a y:(r4),y0       ;   a = 1; y0 = the envelope
    tfr y0,a ifle           ;       no strike: a = the envelope
; --- the CV * 4, 0 for a CV below 0 (in b); the envelope's gain m = d + u 4L (in a)
    move x:$0,y1            ; @in2  y1 = CV
    tfr y1,b x:(r3)+,x0 a,y0        ;   b = CV; x0 = Decay amt; y0 = E, the envelope this sample
    abs b x:$0,x1           ; @in3  x1 = Decay CV
    mpy x1,x0,a x:(r3)+,x0  ;       a = u; x0 = 4L
    add y1,b x:(r3)+,x1     ;       CV + |CV|; x1 = CV amt
    asl b x:(r3)+,a a,y1    ;       CV * 4, or 0; a = d; y1 = u
    mac x0,y1,a             ;       m = d + u 4L
; --- E + CV amt * CV * 4 (in b); the envelope, a sample later (in a)
    tfr y0,b b,y1           ;       b = E; y1 = CV * 4, at most 1 (the limiter)
    mac y1,x1,b a,x0        ;       b = E + CV amt * CV * 4; x0 = m, at most 1
    mpy y0,x0,a x:(r3)+,x1  ;       a = m E; x1 = Level's knob / 512
    move x:(r3)+,y0         ;       y0 = 5/6
; --- Level glides (in a): s + K / 512 - s / 512; t = Level + the rest
    tfr x1,a a,y:(r4)+      ;       a = Level's knob / 512; the envelope kept
    move y:(r4),y1          ;       y1 = Level
    add y1,a x:(r3)+,x1     ;       x1 = K
    mac -y1,#$9,a           ;       a = Level, a sample on
    move x:(r3)+,y1         ;       y1 = -0.3 K
    add b,a a,y:(r4)+       ;       a = t; Level kept
    tfr y1,b x:$0,x0        ; @in0  b = -0.3 K; x0 = In
    move a,y1               ;       y1 = t, at most 1 (the limiter)
; --- g = t / 0.3, at most 1; Env = (t - 0.3) K, at least 0; Out = g In
    mpy y1,y0,a             ;       t * 5/6
    asl #$2,a,a             ;       t / 0.3
    mac y1,x1,b             ;       (t - 0.3) K
    clr b iflt              ;       below 0.3: 0
    move a,y1               ;       y1 = g, at most 1 (the limiter)
    mpy x0,y1,a b,x:$0      ; @out1 Env; a = g In
    nop                     ;       the next module's word 0 goes here
    move a,x:$0             ; @out0 Out
