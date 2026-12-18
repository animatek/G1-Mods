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
; A rising edge at Trig (above 0, and not above 0 a sample ago) starts the attack (2026-12-16; until then it set the
; envelope to 1 in one sample, a click on every strike): the envelope rises by r a sample, from where it is, to 1 (0 to
; 1 in 2 ms, a vactrol's few milliseconds, r from build.py), then falls: every sample it is multiplied by m = d + u * 4L
; (held to 1), where d = 1 - L is Decay's gain (StrikeFold's, Osc String's law) and u = Decay amt * Decay CV: the CV
; scales the envelope's loss L by 1 - 4u, so a full unipolar CV at Decay amt 127 holds the strike as long as it lasts,
; half of it doubles the time and a full negative one halves it. With no Decay CV (or Decay amt 0) m is d and the
; fall is StrikeFold's, word for word. 4L is the Decay knob's second word (build.py), so the DSP has no shift to make
; and no limit to keep: m >= d - 4L >= 0.375 for a CV within -1..1.
; One state S holds both: above 0 the attack (S rises by r; past 1, the extension bit set, it is negated: -1, the
; top), below 0 the fall (S = S m), 0 at rest; the envelope E is |S|. A strike makes S |S| + r, above 0 wherever the
; envelope was. The choice is three conditional instructions on S's sign (`ifgt.u`, `ifes`, `iflt`), no branch.
; Level glides: its knob writes the value / 512, and the word the code uses moves 1/512 of the way to it each
; sample (5 ms at 96 kHz), s + K / 512 - s * 2^-9, an add and a `mac -s,#$9` (the product by 2^-9 is exact, as
; StrikeFold's by its 1/512 word), so a knob step does not tick.
; Cycles: 39 on the chip, its only way through, no stall (tools/dspstall.py; 33 before the attack): no branch, every
; word but three constants read in the parallel move of an instruction that computes (they fill the places where a
; move would wait for the instruction before). m is computed first (in b, while a finds the strike), the next S
; after the strike in b, then the CV in a, Level's glide in a and the sum in b.
; X (10 words): [0] Decay amt, [1] 4L, [2] d, [3] Trig's last value (the LED's word), [4] r, [5] CV amt, [6] Level's
; knob / 512, [7] 5/6, [8] K, [9] -0.3 K. Decay amt and CV amt are fractions (value / 128); d and 4L both come from
; Decay's knob.
; Y (2 words): [0] S, the envelope's state, [1] Level (gliding).
; Word 0 runs in the previous module's nop slot (no a or b); no branch.

; --- the envelope's gain m = d + u 4L (in b); a strike (Trig above 0, and not a sample ago: a above 0)
    move x:$0,x1                    ; @in3  x1 = Decay CV
    move x:(r3)+,x0                 ;       x0 = Decay amt
    mpy x1,x0,a x:(r3)+,x0          ;       a = u; x0 = 4L
    move x:$0,x1                    ; @in1  x1 = Trig
    move x:(r3)+,b a,y1             ;       b = d; y1 = u
    mac x0,y1,b x:(r3),a y:(r4),y0  ;       b = m = d + u 4L; a = Trig's last value; y0 = S
    tst a x1,x:(r3)+                ;       Trig kept
    tfr x1,a ifle                   ;       not above 0 a sample ago: a = Trig
    clr a ifgt                      ;       above 0 already: no strike
    tst a b,y1                      ;       a strike?; y1 = m, at most 1 (the limiter)
; --- S: a strike makes it |S| + r; then the attack, the top or the fall, by its sign (in b)
    tfr y0,b x:(r3)+,x0             ;       b = S; x0 = r
    abs b ifgt                      ;       a strike: |S|, the envelope where it is
    add x0,b ifgt                   ;       and r: S above 0, an attack
    tst b                           ;       S
    add x0,b ifgt.u                 ;       above 0, the attack: S + r
    neg b ifes                      ;       past 1: -1, the top; the decay starts there
    mpy y1,y0,b iflt                ;       below 0, the decay: S m
; --- the CV * 4, 0 for a CV below 0 (in a); E + CV amt * CV * 4 (in b); Level glides (in a): t = Level + the rest
    move x:$0,y1                    ; @in2  y1 = CV
    tfr y1,a b,y:(r4)+              ;       a = CV; S kept
    abs a x:(r3)+,x1                ;       |CV|; x1 = CV amt
    add y1,a x:(r3)+,x0             ;       CV + |CV|; x0 = Level's knob / 512
    asl a y:(r4),y1                 ;       CV * 4, or 0; y1 = Level
    abs b                           ;       E = |S|
    tfr x0,a a,y0                   ;       a = Level's knob / 512; y0 = CV * 4, at most 1 (the limiter)
    mac x1,y0,b                     ;       b = E + CV amt * CV * 4
    add y1,a x:(r3)+,x1             ;       x1 = 5/6
    mac -y1,#$9,a                   ;       a = Level, a sample on
    move x:(r3)+,y0                 ;       y0 = K
    add b,a x:(r3)+,b a,y:(r4)+     ;       a = t; b = -0.3 K; Level kept
    move x:$0,x0                    ; @in0  x0 = In
    move a,y1                       ;       y1 = t, at most 1 (the limiter)
; --- g = t / 0.3, at most 1; Env = (t - 0.3) K, at least 0; Out = g In
    mpy y1,x1,a                     ;       t * 5/6
    asl #$2,a,a                     ;       t / 0.3
    mac y1,y0,b                     ;       (t - 0.3) K
    clr b iflt                      ;       below 0.3: 0
    move a,y1                       ;       y1 = g, at most 1 (the limiter)
    mpy x0,y1,a b,x:$0              ; @out1 Env; a = g In
    nop                             ;       the next module's word 0 goes here
    move a,x:$0                     ; @out0 Out
