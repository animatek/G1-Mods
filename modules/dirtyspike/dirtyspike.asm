; DirtySpike (G1-Mods, frame8's variant 42): a waveshaper from a sine through a spike to a glitched triangle,
; after the Make Noise DPO's Shape.
;   inputs 0 In, 1 CV        output 0 Out
;   parameters 0 Shape, 1 CV amt, 2 Level
; Audio rate, memoryless (but for the glides). In is taken four times (an oscillator's sine, which peaks
; at a quarter, fills -1..1; louder clips there): u. Two shapes are made of it, and Shape moves between
; them and the sine:
; - the spike S = u q^15, q = 1 - alpha (1 - u^2): alpha 0 is the sine itself, and as alpha grows the
;   wave narrows around its peaks, all the way to u^31 at alpha 1: a thin spike, rich in high harmonics;
; - the triangle T = c1 u + c3 u^3 + c7 u^7 + c15 u^15, the polynomial nearest a triangle made from a
;   sine (2/pi asin u, within 0.04), on the way to which u^3, u^7, u^15 come for free.
; s = Shape + CV amt * CV * 4, at least 0 (the knob is s / 4 in its word, so the CV needs no shift):
; - the first half: alpha = (2 s)^2, the sine narrowing into the spike (squared: the change spread evenly
;   over the knob); at 64 it is the spike;
; - the second half: y = S + cc (T - 1.5 S), cc = 2 s - 1, held to 0..1: the spike's sign goes through 0 at
;   cc = 2/3 (the phase reversal, the level dipping) and ends turned over in the triangle's tips: at 127
;   T - S / 2, a triangle with a notch at each peak, the glitched triangle.
; Shape and Level glide: each knob writes a word of its own, and the word the code uses moves 1/512 of
; the way to it each sample (5 ms at 96 kHz), so a knob step does not jump the wave.
; X data (11 words), in the order the code meets them; r3 walks through them:
; [0-3] c1, c3, c7, c15, [4] Shape's knob (s / 4), [5] Shape (gliding), [6] CV amt, [7] 1 ($7FFFFF),
; [8] 1 again, [9] Level's knob, [10] Level (gliding). CV amt is a fraction (value / 128), Level a
; fraction scaled to the stock oscillators' level (build.py).
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or after it.

    move x:$0,x0            ; @in0  x0 = In
    tfr x0,b
    asl #$2,b,b             ;       4 In
    move b,x0               ;       x0 = u, held to -1..1 (the limiter)
; --- the triangle, with u^3, u^7, u^15 on the way: a = T
    mpy x0,x0,b x:(r3)+,x1  ;       b = u^2; x1 = c1
    mpy x1,x0,a b,y0        ;       a = c1 u; y0 = u^2
    mpy y0,x0,b x:(r3)+,x1  ;       u^3; x1 = c3
    move b,y1
    mac y1,x1,a             ;       + c3 u^3
    mpy y0,y0,b             ;       u^4
    move b,y0
    mpy y1,y0,b x:(r3)+,x1  ;       u^7; x1 = c7
    move b,y1
    mac y1,x1,a             ;       + c7 u^7
    mpy y0,y0,b             ;       u^8
    move b,y0
    mpy y1,y0,b x:(r3)+,x1  ;       u^15; x1 = c15
    move b,y1
    mac y1,x1,a             ;       + c15 u^15: a = T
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
    tst b
    clr b iflt
    move b,y0               ;       y0 = 2 s, at most 1 (the limiter)
    sub x1,b                ;       2 s - 1
    tst b
    clr b iflt
    mpy y0,y0,b b,y1        ;       b = alpha; y1 = cc, 0..1 (the limiter)
; --- q = 1 - alpha + alpha u^2
    move b,y0               ;       y0 = alpha
    mpy x0,x0,b             ;       u^2
    move b,x1
    mpy x1,y0,b             ;       alpha u^2
    sub y0,b x:(r3)+,x1     ;       - alpha; x1 = 1
    add x1,b                ;       b = q
; --- the spike: b = u q^15
    move b,y0
    mpy y0,y0,b y0,x1       ;       q^2; x1 = q
    move b,y0
    mpy x1,y0,b             ;       q^3
    move b,x1
    mpy y0,y0,b             ;       q^4
    move b,y0
    mpy x1,y0,b             ;       q^7
    move b,x1
    mpy y0,y0,b             ;       q^8
    move b,y0
    mpy x1,y0,b             ;       q^15
    move b,x1
    mpy x1,x0,b             ;       b = S
; --- y = S + cc (T - 1.5 S)
    sub b,a b,x1            ;       T - S; x1 = S
    asr b
    sub b,a                 ;       T - 1.5 S
    move a,x0
    tfr x1,b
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
