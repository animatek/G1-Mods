; DirtySpike (G1-Mods, frame8's variant 42): a waveshaper from a sine through a spike to a glitched triangle,
; after the Make Noise DPO's Shape, with an Angle that moves the spikes along the wave.
;   inputs 0 In, 1 CV, 2 Angle CV        output 0 Out
;   parameters 0 Shape, 1 CV amt, 2 Level, 3 Angle, 4 Angle amt, 5 Drive
; Audio rate, memoryless (but for the glides).
; - Drive: u = In g 16, g = 1/4 + 3/4 Drive / 127, held to -1..1 by the limiter: at Drive 0 an oscillator's
;   sine (it peaks at a quarter) fills -1..1, as before; at 127 a quarter of that does. Louder clips there.
; - Angle sets the level L (-1..1, 1 at 127) at which the spikes form: two narrowing bumps, a positive one
;   where u = L and a negative one where u = -L, each the old spike u q^15 made of its own variable:
;   v+ = 1 - |u - L| held to 0..1 and v- = |u + L| - 1 held to -1..0 (each reaches +-1 at its level and
;   falls off with the distance from it), S = F(v+) + F(v-), F(v) = v q(v)^15, q = 1 - alpha (1 - v^2).
;   At L = 1 (Angle 127) v+ is u where u > 0 and v- is u where u <= 0, so S is the old u q(u)^15 word for word.
;   Below it each spike is a pair at the two places a cycle u crosses its level; at L = 0 the positive and
;   the negative bump meet at the zero crossings and cancel, and below that they have passed each other (the
;   polarity turned over: at L = -1 the old wave upside down).
; - the triangle T = c1 u + c3 u^3 + c7 u^7 + c15 u^15, the polynomial nearest a triangle made from a sine
;   (2/pi asin u, within 0.04), made of u as before (Angle does not move it).
; s = Shape + CV amt * CV * 4, at least 0 (the knob is s / 4 in its word, so the CV needs no shift):
; - the first half: alpha = (2 s)^2, the sine narrowing into the spike; at 64 it is the spike;
; - the second half: y = S + cc (T - 1.5 S), cc = 2 s - 1, held to 0..1: the spike's sign goes through 0 at
;   cc = 2/3 (the phase reversal) and ends turned over in the triangle's tips: at 127 T - S / 2.
; Angle's knob is a / 4 (a = value / 127, a little over 1 at 127 so the glide reaches the top), the CV adds
; Angle amt * CV to it, and -L = 1 - 2 a is held to -1..1 by the limiter: at the top exactly -1.
; Shape, Angle and Level glide: each knob writes a word of its own, and the word the code uses moves 1/512 of
; the way to it each sample (5 ms at 96 kHz), so a knob step does not jump the wave.
; The two spikes' q^15 are made side by side, one in a and one in b, which is why the triangle comes last:
; a holds -1.5 S while T is added to it, the same sums in the same order of exact 56-bit adds as before.
; X data (16 words), in the order the code meets them; r3 walks through them:
; [0] Drive (g), [1] Shape's knob (s / 4), [2] Shape (gliding), [3] CV amt, [4] 1 ($7FFFFF), [5] Angle's
; knob (a / 4), [6] Angle (gliding), [7] Angle amt, [8] -1 ($800000), [9] 1 again, [10-13] c1, c3, c7, c15,
; [14] Level's knob, [15] Level (gliding).
; Y data (3 words, written before they are read each sample): [0] v+, [1] v- then S, [2] cc. u waits in r1
; (audio rate: Clavia's sample interrupt does not run inside the audio code).
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or after it.

    move x:$0,x0            ; @in0  x0 = In
    move x:(r3)+,y0         ;       y0 = g
    mpy y0,x0,b
    asl #$4,b,b             ;       In g 16
    move b,x0               ;       x0 = u, held to -1..1 (the limiter)
; --- Shape glides: g += (knob - g) / 512
    move x:$0,y1            ; @in1  y1 = CV
    move x:(r3)+,b          ;       Shape's knob
    move x:(r3),y0          ;       Shape
    sub y0,b
    asr #$9,b,b
    add y0,b                ;       b = Shape, a sample on
    move b,x:(r3)+          ;       kept
; --- s / 4 = Shape + CV amt * CV; 2 s, at least 0
    move x:(r3)+,x1         ;       x1 = CV amt
    mac y1,x1,b x:(r3)+,x1  ;       s / 4; x1 = 1
    asl #$3,b,b             ;       2 s
    clr b iflt
    move b,y0               ;       y0 = 2 s, at most 1 (the limiter)
    sub x1,b                ;       2 s - 1
    clr b iflt
    mpy y0,y0,b b,y1        ;       b = alpha; y1 = cc, 0..1 (the limiter)
    move y1,y:(r4+$2)       ;       Y[2] = cc, for the end
; --- Angle glides as Shape; -L = 1 - 2 a, a / 4 = Angle + Angle amt * Angle CV
    move x:(r3)+,a b,y1     ;       Angle's knob; y1 = alpha
    move x:(r3),x1          ;       Angle
    sub x1,a
    asr #$9,a,a
    add x1,a
    move a,x:(r3)+          ;       kept
    move x:$0,x1            ; @in2  x1 = Angle CV
    move x:(r3)+,y0         ;       y0 = Angle amt
    mac x1,y0,a x:(r3)+,y0  ;       a / 4; y0 = -1
    asl #$3,a,a             ;       2 a
    neg a
    sub y0,a                ;       1 - 2 a = -L
; --- v+ = 1 - |u - L|, at least 0; v- = |u + L| - 1, at most 0
    tfr x0,b a,x1           ;       b = u; x1 = -L, held to -1..1 (the limiter)
    tfr x0,a x0,r1          ;       a = u; r1 = u, for the triangle
    sub x1,b                ;       u + L
    add x1,a                ;       u - L
    abs b
    abs a
    add y0,a                ;       |u - L| - 1
    add y0,b                ;       |u + L| - 1
    clr b ifgt              ;       b = v-
    neg a                   ;       1 - |u - L|
    clr a iflt              ;       a = v+
; --- q = 1 - alpha + alpha v^2, for each
    move a,x0 a,y:(r4)+     ;       x0 = v+; Y[0] = v+
    mpy x0,x0,a b,y0        ;       a = v+^2; y0 = v-
    mpy y0,y0,b a,x1 y0,y:(r4) ;    b = v-^2; x1 = v+^2; Y[1] = v-
    mpy y1,x1,a b,x1        ;       a = alpha v+^2; x1 = v-^2
    mpy y1,x1,b x:(r3)+,x0  ;       b = alpha v-^2; x0 = 1
    sub y1,a
    sub y1,b
    add x0,a                ;       a = q+
    add x0,b a,y0           ;       b = q-; y0 = q+
; --- q^15 of each, side by side: q^2, q^3 = q q^2, q^4, q^7 = q^3 q^4, q^8, q^15 = q^7 q^8 (a: y0 squared,
;     x1 the other; b: x0 squared, y1 the other)
    mpy y0,y0,a b,x0        ;       q+^2; x0 = q-
    mpy x0,x0,b y0,x1       ;       q-^2; x1 = q+
    move a,y0               ;       y0 = q+^2
    mpy x1,y0,a x0,y1       ;       q+^3; y1 = q-
    move b,x0               ;       x0 = q-^2
    mpy y0,y0,a a,x1        ;       q+^4; x1 = q+^3
    mpy x0,y1,b a,y0        ;       q-^3; y0 = q+^4
    mpy x1,y0,a b,y1        ;       q+^7; y1 = q-^3
    mpy x0,x0,b a,x1        ;       q-^4; x1 = q+^7
    mpy y0,y0,a b,x0        ;       q+^8; x0 = q-^4
    mpy x0,y1,b a,y0        ;       q-^7; y0 = q+^8
    mpy x1,y0,a b,y1        ;       q+^15; y1 = q-^7
    mpy x0,x0,b a,x1        ;       q-^8; x1 = q+^15
    move b,x0 y:(r4)-,y0    ;       x0 = q-^8; y0 = v-
    mpy x0,y1,b y:(r4)+,x0  ;       q-^15; x0 = v+
    mpy x1,x0,a b,x1        ;       a = F(v+); x1 = q-^15
    mpy x1,y0,b             ;       b = F(v-)
    add b,a                 ;       a = S
; --- -1.5 S, and S kept for the end
    tfr a,b a,y:(r4)        ;       b = S; Y[1] = S
    asr b r1,x0             ;       S / 2; x0 = u
    add b,a
    neg a                   ;       a = -1.5 S
; --- the triangle, with u^3, u^7, u^15 on the way: a = T - 1.5 S
    mpy x0,x0,b x:(r3)+,x1  ;       b = u^2; x1 = c1
    mac x1,x0,a b,y0        ;       + c1 u; y0 = u^2
    mpy y0,x0,b x:(r3)+,x1  ;       u^3; x1 = c3
    move b,y1
    mac y1,x1,a             ;       + c3 u^3
    mpy y0,y0,b y:(r4)+,x0  ;       u^4; x0 = S
    move b,y0
    mpy y1,y0,b x:(r3)+,x1  ;       u^7; x1 = c7
    move b,y1
    mac y1,x1,a             ;       + c7 u^7
    mpy y0,y0,b             ;       u^8
    move b,y0
    mpy y1,y0,b x:(r3)+,x1  ;       u^15; x1 = c15
    move b,y1
    mac y1,x1,a y:(r4)+,y1  ;       + c15 u^15: a = T - 1.5 S; y1 = cc
; --- y = S + cc (T - 1.5 S)
    tfr x0,b a,x0           ;       b = S; x0 = T - 1.5 S
    mac x0,y1,b             ;       b = y
; --- the level, Level gliding as Shape
    move x:(r3)+,a          ;       Level's knob
    move x:(r3),y1          ;       Level
    sub y1,a
    asr #$9,a,a
    add y1,a
    move a,x:(r3)+ a,y1     ;       y1 = Level, kept; r3 -> past the data
    move b,x0
    mpy x0,y1,b
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
