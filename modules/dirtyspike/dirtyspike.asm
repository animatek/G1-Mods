; DirtySpike (G1-Mods, frame8's variant 42): a waveshaper from a sine through a spike to a glitched triangle,
; after the Make Noise DPO's Shape, with an Angle that moves the spikes along the wave.
;   inputs 0 In, 1 CV, 2 Angle CV        output 0 Out
;   parameters 0 Shape, 1 CV amt, 2 Level, 3 Angle, 4 Angle amt, 5 Drive
; Audio rate, memoryless (but for the glides).
; - Drive: u = In g 16, g = 1/4 + 3/4 Drive / 127, held to -1..1 by the limiter: at Drive 0 an oscillator's
;   sine (it peaks at a quarter) fills -1..1, as before; at 127 a quarter of that does. Louder clips there.
; - Angle sets the level L (-1..1, 1 at 127) at which the spikes form: a positive bump where u = L and a
;   negative one where u = -L, S = b(u - L) - b(u + L), b(d) = (1 - (t q)^2)^16, q = 16 Q |d| held to 1:
;   smooth, no corner (the first Angle version's (1 - |u - L|)^31 had one at its tip, and aliased).
; - the bump's width follows the wave: Q = RC / m, m = max(du, DUMIN), du the larger of the wave's last two
;   steps (|u - u1|, kept from sample to sample), so a bump is never narrower than two steps of the wave (no
;   aliasing at any pitch or Angle); a slow wave gets DUMIN's width, the first DirtySpike's spike (12 degrees
;   of a sine at Angle 127, its top a little flatter). One 14-step division a sample (13 bits of Q: 16 would take
;   0.3 dB off the noise at 1.3 kHz).
;   Below the top each spike is a pair at the two places a cycle u crosses its level; at L = 0 the positive and
;   the negative bump meet at the zero crossings and cancel, and below that they have passed each other (the
;   polarity turned over: at L = -1 the top's wave upside down).
; - the triangle T = c1 u + c3 u^3 + c7 u^7 + c15 u^15, the polynomial nearest a triangle made from a sine
;   (2/pi asin u, within 0.04), made of u as before (Angle does not move it).
; s = Shape + CV amt * CV * 4, at least 0 (the knob is s / 4 in its word, so the CV needs no shift); t = 2 s
; held to 0..1, cc = 2 s - 1 held to 0..1:
; - the first half: y1 = u + t (S - u), and t in the bumps (alpha = t^2 in the float reference): the sine at 0,
;   narrowing into the spikes at 64;
; - the second half: y = y1 + cc (T - 1.5 y1): the spike's sign goes through 0 at cc = 2/3 (the phase
;   reversal) and ends turned over in the triangle's tips: at 127 T - y1 / 2. Made at a quarter, so nothing is
;   held (|y| reaches 1.5 where a moved spike meets the triangle's other sign); Level's word is twice the level
;   and takes y / 2.
; Angle's knob is a / 4 (a = value / 127, a little over 1 at 127 so the glide reaches the top), the CV adds
; Angle amt * CV to it, and -L = 1 - 2 a is held to -1..1 by the limiter: at the top exactly -1.
; Shape, Angle and Level glide: each knob writes a word of its own, and the word the code uses moves 1/512 of
; the way to it each sample (5 ms at 96 kHz), so a knob step does not jump the wave.
; The two bumps are made side by side, one in a and one in b.
; X data (21 words), in the order the code meets them, most of them read in the parallel move of an instruction
; that computes; r3 walks through them:
; [0] Drive (g), [1] Shape's knob (s / 4), [2] Shape (gliding), [3] CV amt, [4] 1 ($7FFFFF), [5] Angle's
; knob (a / 4), [6] Angle (gliding), [7] Angle amt, [8] -1 ($800000), [9] u1 and [10] du1 (the last sample's
; u and step, kept), [11] DUMIN, [12] RC, [13] 1, [14] 1, [15-18] c1, c3, c7, c15, [19] Level's knob
; (2 Level), [20] Level (gliding).
; Y data (3 words, written before they are read each sample): [0] t, [1] y1, [2] cc. u waits in r1
; (audio rate: Clavia's sample interrupt does not run inside the audio code).
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or after it.

    move x:$0,x0            ; @in0  x0 = In
    move x:(r3)+,y0         ;       y0 = g
    mpy y0,x0,b x:(r3)+,a   ;       In g; a = Shape's knob
    asl #$4,b,b             ;       In g 16
    move b,x0               ;       x0 = u, held to -1..1 (the limiter)
; --- Shape glides: g += (knob - g) / 512
    move x:(r3),y0          ;       Shape
    sub y0,a
    asr #$9,a,a
    add y0,a                ;       a = Shape, a sample on
    move a,x:(r3)+          ;       kept
; --- s / 4 = Shape + CV amt * CV; t = 2 s and cc = 2 s - 1, each held to 0..1
    move x:$0,y1            ; @in1  y1 = CV
    move x:(r3)+,x1         ;       x1 = CV amt
    mac y1,x1,a x:(r3)+,x1  ;       s / 4; x1 = 1
    asl #$3,a,a             ;       2 s
    clr a iflt
    move a,y0               ;       y0 = t, at most 1 (the limiter)
    sub x1,a                ;       2 s - 1
    clr a iflt
    move a,y:(r4+$2)        ;       Y[2] = cc, at most 1 (the limiter), for the end
; --- Angle glides as Shape; -L = 1 - 2 a, a / 4 = Angle + Angle amt * Angle CV
    move x:(r3)+,a          ;       Angle's knob
    move x:(r3),x1          ;       Angle
    sub x1,a y0,y:(r4)      ;       Y[0] = t
    asr #$9,a,a
    add x1,a
    move a,x:(r3)+          ;       kept
    move x:$0,x1            ; @in2  x1 = Angle CV
    move x:(r3)+,y0         ;       y0 = Angle amt
    mac x1,y0,a x:(r3)+,y0  ;       a / 4; y0 = -1
    asl #$3,a,a             ;       2 a
    neg a
    sub y0,a                ;       1 - 2 a = -L
; --- the wave's step: du = max(|u - u1|, du1), m = max(du, DUMIN) (as a + max(b - a, 0): the last add, of two
;     values not under 0, leaves the carry clear for div); Q = RC / m, 13 bits (14 steps)
    move x:(r3),a a,y0      ;       a = u1; y0 = -L, held to -1..1 (the limiter)
    sub x0,a x0,x:(r3)+     ;       u1 - u; u1 = u, kept
    abs a x:(r3),x1         ;       a = |u - u1|; x1 = du1
    sub x1,a a,x:(r3)+      ;       |u - u1| - du1; du1 = |u - u1|, kept (held to 1)
    clr a iflt
    add x1,a x:(r3)+,x1     ;       a = du; x1 = DUMIN
    sub x1,a
    clr a iflt
    add x1,a                ;       a = m
    move x:(r3)+,a a,y1     ;       a = RC; y1 = m
    rep #<$e                ;       rep #14
    div y1,a                ;       14 bits in a0 (the first is the sign's)
    move a0,a
    lsl #$a,a               ;       a1 = Q (under 0.59)
; --- each bump: q = 16 Q |d| held to 0..1 (d = u - L, u + L), b = (1 - (t q)^2)^16; side by side
    tfr x0,b a,x1           ;       b = u; x1 = Q
    tfr x0,a x0,r1          ;       a = u; r1 = u, for the triangle
    add y0,a                ;       u - L
    sub y0,b                ;       u + L
    abs a
    abs b
    asr a
    asr b a,y0              ;       halves (a distance is up to 2); y0 = |u - L| / 2
    mpy x1,y0,a b,y0        ;       Q |u - L| / 2; y0 = |u + L| / 2
    mpy x1,y0,b y:(r4)+,y1  ;       Q |u + L| / 2; y1 = t
    asl #$5,a,a
    asl #$5,b,b             ;       16 Q |d|
    move a,y0               ;       y0 = q+, at most 1 (the limiter)
    mpy y1,y0,a b,x0        ;       t q+; x0 = q-, at most 1
    mpy x0,y1,b x:(r3)+,a a,y0 ;    t q-; a = 1; y0 = t q+
    mac -y0,y0,a b,x0       ;       a = 1 - (t q+)^2; x0 = t q-
    move x:(r3)+,b          ;       b = 1
    mac -x0,x0,b a,y0       ;       b = 1 - (t q-)^2; y0 = 1 - (t q+)^2
    mpy y0,y0,a b,x0        ;       ^2 (a: y0 squared, b: x0 squared, each moved for the other)
    mpy x0,x0,b a,y0
    mpy y0,y0,a b,x0        ;       ^4
    mpy x0,x0,b a,y0
    mpy y0,y0,a b,x0        ;       ^8
    mpy x0,x0,b a,y0
    mpy y0,y0,a b,x0        ;       ^16: a = b(u - L)
    mpy x0,x0,b r1,x1       ;       b = b(u + L); x1 = u
; --- S = b(u - L) - b(u + L); y1 = u + t (S - u): the sine at Shape 0, the spikes at 64
    sub b,a                 ;       a = S
    tfr x1,b a,x0           ;       b = u; x0 = S
    mac x0,y1,b             ;       u + t S (y1 = t still)
    mac -y1,x1,b            ;       b = y1 = u + t S - t u
; --- -1.5 y1, and y1 kept for the end
    tfr b,a b,y:(r4)        ;       a = y1; Y[1] = y1
    asr b r1,x0             ;       y1 / 2; x0 = u
    add b,a
    neg a                   ;       a = -1.5 y1
; --- the triangle, with u^3, u^7, u^15 on the way: a = T - 1.5 y1
    mpy x0,x0,b x:(r3)+,x1  ;       b = u^2; x1 = c1
    mac x1,x0,a b,y0        ;       + c1 u; y0 = u^2
    mpy y0,x0,b x:(r3)+,x1  ;       u^3; x1 = c3
    move b,y1
    mac y1,x1,a             ;       + c3 u^3
    mpy y0,y0,b y:(r4)+,x0  ;       u^4; x0 = y1
    move b,y0
    mpy y1,y0,b x:(r3)+,x1  ;       u^7; x1 = c7
    move b,y1
    mac y1,x1,a             ;       + c7 u^7
    mpy y0,y0,b             ;       u^8
    move b,y0
    mpy y1,y0,b x:(r3)+,x1  ;       u^15; x1 = c15
    move b,y1
    mac y1,x1,a y:(r4)+,y1  ;       + c15 u^15: a = T - 1.5 y1; y1 = cc
; --- y = y1 + cc (T - 1.5 y1), made at a quarter so nothing is held (|y| is up to 1.5 where a spike meets
;     the triangle's other sign: a limiter there would put a corner in the wave)
    asr #$2,a,a
    tfr x0,b a,x0           ;       b = y1; x0 = (T - 1.5 y1) / 4
    asr #$2,b,b
    mac x0,y1,b x:(r3)+,a   ;       y / 4; a = Level's knob
; --- the level, Level gliding as Shape (Level's word is twice the level: it takes y / 2)
    asl b x:(r3),x1         ;       b = y / 2; x1 = Level
    sub x1,a
    asr #$9,a,a
    add x1,a b,x0           ;       x0 = y / 2
    move a,x:(r3)+ a,y1     ;       y1 = Level, kept; r3 -> past the data
    mpy x0,y1,b             ;       y Level
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
