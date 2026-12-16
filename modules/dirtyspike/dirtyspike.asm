; DirtySpike (G1-Mods, frame8's variant 42): a waveshaper from a sine through a spike to a glitched triangle,
; after the Make Noise DPO's Shape, with an Angle that moves the spikes along the wave.
;   inputs 0 In, 1 CV, 2 Angle CV        output 0 Out
;   parameters 0 Shape, 1 CV amt, 2 Level, 3 Angle, 4 Angle amt, 5 Drive
; Audio rate, memoryless but for the glides and the step (below). The float reference is
; tools/dirtyspike_aa_model.py in the work repo (spike() and shape()).
; - Drive: u = In g 16, g = 1/4 + 3/4 Drive / 127, held to -1..1 by the limiter: at Drive 0 an oscillator's
;   sine (it peaks at a quarter) fills -1..1, as before; at 127 a quarter of that does. Louder clips there.
; - Angle sets the level L (-1..1, 1 at 127) at which the spikes form: two narrowing bumps, a positive one
;   where u = L and a negative one where u = -L, the first DirtySpike's spike u q^15 made of a variable of
;   its own: S = F(u - L) - F(u + L), F(d) = v q^15, v = 1 - |d| held to 0..1, q = 1 - alpha (1 - vk^2).
;   At L = 1 (Angle 127) S is the old u q(u)^15 word for word. Below it each spike is a pair at the two
;   places a cycle u crosses its level; at L = 0 the positive and the negative bump meet at the zero
;   crossings and cancel, and below that they have passed each other (at L = -1 the top's wave upside down).
; - A moved spike's protection: at the top the spike's tip is at the wave's peak, where the wave turns and
;   moves slowly; moved, its tip (a corner in (1 - |d|)^31) sits where the wave is steep and aliased (-26 dB
;   off the harmonics at 330 Hz, -10 dB at 1.3 kHz). So q's variable vk is widened and its tip rounded as
;   far as the wave moves in a sample, and only away from the top:
;   vk = max(0, 1 - zr), zr = z + p max(0, eps - z)^2 / (2 eps), z = k |d|, with
;   step = max(|u - u1| + |L - L1|, the same a sample ago) (L moves too, at audio rate from the mod bus),
;   r = DUMIN / max(alpha step, DUMIN / 64), k = 1 - p (1 - min(1, r)), eps = EPS0 / max(1, r) and
;   p = min(1, 16 (1 - |L|)): 0 at the top (k = 1, nothing rounded: vk = v), 1 from Angle 124 down. A slow
;   wave keeps the first spike's width; where the wave is steep the spike is wider and its peak lower (a 349 Hz
;   sine's: 0.81 at Angle 124, about 0.64 from 120 down; 0.32 at 1.3 kHz, Angle 70): band-limited, the price
;   of no aliasing.
;   The code keeps the top exact by writing it in v: X = PG v, W = max(0, v - X + E2) = max(0, eps - z),
;   vk = max(0, v - X + PG - W W2) with PG = p (1 - min(1, r)), E2 = eps - 1 + PG, W2 = W p / (2 eps): every
;   term with p in it is 0 at the top, and vk is v. rho = r / 64 = DM64 / m (m = max(alpha step, DM64)) by a
;   reciprocal, not a division: m = x 2^e (clb, normf), a cubic in x, shifted by e (within 0.18 %).
; - the triangle T = c1 u + c3 u^3 + c7 u^7 + c15 u^15, the polynomial nearest a triangle made from a sine
;   (2/pi asin u, within 0.04), made of u as before (Angle does not move it).
; s = Shape + CV amt * CV * 4, at least 0 (the knob is s / 4 in its word, so the CV needs no shift):
; - the first half: alpha = (2 s)^2, the sine narrowing into the spike; at 64 it is the spike;
; - the second half: y = S + cc (T - 1.5 S), cc = 2 s - 1, held to 0..1: the spike's sign goes through 0 at
;   cc = 2/3 (the phase reversal) and ends turned over in the triangle's tips: at 127 T - S / 2. Nothing is
;   held: |y| reaches 1.5 where a moved spike meets the triangle's other sign. T - 1.5 S goes into the multiply
;   held (as the first DirtySpike's) and what the limiter cut is added after it, and y over 1 is multiplied by
;   Level on its own, so where nothing is cut the words are the first DirtySpike's.
; Angle's knob is a / 4 (a = value / 127, a little over 1 at 127 so the glide reaches the top), the CV adds
; Angle amt * CV to it, and -L = 1 - 2 a is held to -1..1 by the limiter: at the top exactly -1.
; Drive, Shape, Angle and Level glide: each knob writes a word of its own, and the word the code uses moves 1/512
; of the way to it each sample (5 ms at 96 kHz), so a knob step does not jump the wave. Shape's, Angle's and
; Level's as s + (K - s) / 512 (a sub, a shift, an add: their knobs' words do not divide by 512, and the first
; DirtySpike's words depend on where the glide stops); Drive's as an add and a mac on its knob's word, which the
; 68k divides by 512 (g + K / 512 - g / 512: at Drive 0, the default, g does not move at all).
; The two spikes' q^15 are made side by side, one in a and one in b, which is why the triangle comes last:
; a holds -1.5 S while T is added to it, the same sums in the same order of exact 56-bit adds as before.
; Cycles (2026-12-15, 190 -> 160, the same words out but while Drive's glide moves): the X words in the order
; the code meets them and the states in Y, both read in the parallel moves of the instructions that compute (two
; at once where one is X and one Y); the inputs read that way too; -1 as an immediate; the maxima by `max`;
; q = (1 - alpha) + alpha vk^2; each power of q and of u moved out of its accumulator by the multiply that
; writes the next power there.
; X data (26 words), in the order the code meets them; r3 walks through them:
; [0] Drive's knob / 512, [1] 1/512, [2] Shape's knob (s / 4), [3] CV amt, [4] 1 ($7FFFFF), [5] Angle's knob
; (a / 4), [6] Angle amt, [7] -1 ($800000), [8] u1, [9] -L1 and [10] the step (the last sample's, kept),
; [11] DM64 (DUMIN / 64), [12-15] the reciprocal's c3, c2, c1, c0, [16] CE (EPS0 / DUMIN / 4), [17] EPS0 - 1,
; [18] 1/64, [19] -K, [20] 1, [21-24] c1, c3, c7, c15, [25] Level's knob.
; Y data (10 words; the glides' states kept, the rest written before they are read each sample): [0] g,
; [1] Shape, [2] Angle, [3] cc, [4] alpha, [5] v-, [6] v+, [7] E2, [8] vk+ then S, [9] Level. u waits in r1
; (audio rate: Clavia's sample interrupt does not run inside the audio code).
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 200 -> 188 cycles on the chip's dearest way (160 ->
; 159 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,x0            ; @in0  x0 = In
    move x:(r3)+,a y:(r4),y0 ;      a = Drive's knob / 512; y0 = g
    add y0,a x:(r3)+,x1     ;       x1 = 1/512
    mac -x1,y0,a x:(r3)+,b  ;       g, a sample on; b = Shape's knob
    move a,x1 a,y:(r4)+     ;       x1 = g; kept
    mpy x1,x0,a x:(r3)+,x1 y:(r4),y0 ; In g; x1 = CV amt; y0 = Shape
    asl #$4,a,a             ;       In g 16
    sub y0,b a,x0           ;       x0 = u, held to -1..1 (the limiter)
    asr #$9,b,b
    add y0,b x:$0,y1        ; @in1  y1 = CV
    mac y1,x1,b x:(r3)+,x1 b,y:(r4)+ ; s / 4; x1 = 1; Shape kept
    asl #$3,b,b             ;       2 s
    clr b iflt
    sub x1,b b,y0           ;       y0 = t; 2 s - 1
    clr b iflt              ;       cc
    mpy y0,y0,a b,y1        ;       a = alpha; y1 = cc
    move x:(r3)+,b y:(r4),y0 ;      b = Angle's knob; y0 = Angle
    sub y0,b x:(r3)+,x1     ;       x1 = Angle amt
    asr #$9,b,b
    add y0,b x:$0,y0        ; @in2  y0 = Angle CV
    mac x1,y0,b x:(r3)+,x1 b,y:(r4)+ ; a / 4; x1 = -1; Angle kept
    asl #$3,b,b             ;       2 a
    neg b y1,y:(r4)+        ;       Y cc
    sub x1,b a,y1           ;       b = -L; y1 = alpha
    tfr x0,a b,y0           ;       a = u; y0 = -L
    tfr x0,b x0,r1          ;       b = u; r1 = u
    sub y0,b y1,y:(r4)+     ;       u + L; Y alpha
    add y0,a                ;       u - L
    abs b
    abs a
    add x1,b                ;       |u + L| - 1
    neg b
    clr b iflt              ;       v-
    add x1,a y0,x1          ;       |u - L| - 1; x1 = -L
    neg a b,y:(r4)+         ;       Y v-
    clr a iflt              ;       v+
    move x:(r3),b           ;       b = u1; Y v+
    sub x0,b x0,x:(r3)+ a,y:(r4) ;       u1 - u; u1 = u
    abs b x:(r3),a          ;       a = L1
    sub x1,a x1,x:(r3)+     ;       L1 - -L; L1 = -L
    abs a
    add b,a x:(r3),b        ;       the step now; a sample ago's
    max a,b a,x:(r3)+       ;       b = step; the step now kept (held to 1)
    move b,x0               ;       x0 = step, at most 1
    mpy x0,y1,a x:(r3)+,b   ;       alpha step; b = DM64
    max a,b x:(r3)+,y1      ;       b = m; y1 = c3
    clb b,a
    move b,x0               ;       x0 = m
    normf a1,b              ;       b = x
    add #<$8,a
    move x:(r3)+,b b,y0     ;       b = c2; y0 = x
    mac y1,y0,b
    move x:(r3)+,b b,y1     ;       b = c1
    mac y1,y0,b
    move x:(r3)+,b b,y1     ;       b = c0
    mac y1,y0,b x:(r3)+,y0  ;       C1 y; y0 = CE
    normf a1,b              ;       b = rho
    mpy y0,x0,a #$80,y0     ;       m CE; y0 = -1
    asl #$2,a,a
    add y0,a x:(r3)+,y0     ;       y0 = EPS0 - 1
    cmp y0,a
    tfr y0,a ifgt           ;       a = e - 1
    tfr b,a x:(r3)+,b a,y0  ;       a = rho; b = 1/64; y0 = e - 1
    max a,b                 ;       b = rhoM
    sub b,a b,x0            ;       rho - rhoM; x0 = rhoM
    asl #$6,a,a             ;       -G
    tfr x1,b                ;       b = -L
    abs b #$80,y1           ;       |L|; y1 = -1
    add y1,b a,x1           ;       x1 = -G
    asl #$4,b,b
    move b,y1               ;       -p
    mpy x0,y1,a x:(r3)+,x0  ;       -p rhoM; x0 = -K
    mpy y1,x1,b a,y1        ;       b = PG; y1 = -p rhoM
    mpy x0,y1,a             ;       a = PIE
    add y0,b b,x1 y:(r4)+,y0 ;       b = E2; y0 = v+; x1 = PG
    tfr y0,a a,x0           ;       a = v+; x0 = PIE
    mac -x1,y0,a b,y:(r4)+  ;       v - X; Y E2
    add a,b                 ;       e - z
    clr b iflt              ;       W
    add x1,a b,y0           ;       v - X + PG; y0 = W
    mpy y0,x0,b             ;       W PIE
    asl #$b,b,b             ;       W2
    move b,y1
    mac -y1,y0,a            ;       vk+
    clr a iflt
    move y:(r4-$3),y0       ;       y0 = v-
    tfr y0,b a,y:(r4)-      ;       b = v-; Y vk+
    mac -x1,y0,b y:(r4)+,a  ;       a = E2
    add b,a
    clr a iflt              ;       W
    add x1,b a,y0
    mpy y0,x0,a
    asl #$b,a,a
    move y:(r4),x0          ;       x0 = vk+
    move a,y1
    mac -y1,y0,b            ;       vk-
    clr b iflt
    move y:(r4-$4),y1       ;       y1 = alpha
    mpy x0,x0,a b,y0        ;       a = vk+^2; y0 = vk-
    mpy y0,y0,b a,x1        ;       b = vk-^2; x1 = vk+^2
    move x:(r3)+,a          ;       a = 1
    sub y1,a b,y0           ;       1 - alpha; y0 = vk-^2
    tfr a,b
    mac y1,x1,a             ;       a = q+
    mac y1,y0,b a,y0        ;       b = q-; y0 = q+
    mpy y0,y0,a b,x0        ;       q+^2; x0 = q-
    mpy x0,x0,b y0,x1       ;       q-^2; x1 = q+
    move a,y0               ;       y0 = q+^2
    mpy x1,y0,a x0,y1       ;       q+^3; y1 = q-
    mpy y0,y0,b b,x0        ;       q+^4; x0 = q-^2
    mpy x0,y1,a a,x1        ;       q-^3; x1 = q+^3
    mpy x0,x0,b b,y0        ;       q-^4; y0 = q+^4
    mpy x1,y0,a a,y1        ;       q+^7; y1 = q-^3
    mpy y0,y0,b b,x0        ;       q+^8; x0 = q-^4
    mpy x0,y1,a a,x1        ;       q-^7; x1 = q+^7
    mpy x0,x0,b b,y0        ;       q-^8; y0 = q+^8
    mpy x1,y0,a a,y1        ;       q+^15; y1 = q-^7
    move b,x0               ;       x0 = q-^8
    mpy x0,y1,b a,x1        ;       q-^15; x1 = q+^15
    move y:(r4-$2),y0       ;       y0 = v+
    mpy x1,y0,a b,x1        ;       a = F(v+); x1 = q-^15
    move y:(r4-$3),y0       ;       y0 = v-
    mpy x1,y0,b             ;       b = F(v-)
    sub b,a                 ;       a = S
    tfr a,b                 ;       b = S; Y[5] = S
    asr b r1,x0             ;       S / 2; x0 = u
    add b,a a,y:(r4)
    mpy x0,x0,b             ;       b = u^2
    neg a x:(r3)+,x1        ;       a = -1.5 S; x1 = c1
    mac x1,x0,a b,y0        ;       + c1 u; y0 = u^2
    mpy y0,x0,b x:(r3)+,x1  ;       u^3; x1 = c3
    mpy y0,y0,b b,y1        ;       u^4; y1 = u^3
    mac y1,x1,a b,y0        ;       + c3 u^3; y0 = u^4
    mpy y1,y0,b x:(r3)+,x1  ;       u^7; x1 = c7
    mpy y0,y0,b b,y1        ;       u^8; y1 = u^7
    mac y1,x1,a b,y0        ;       + c7 u^7; y0 = u^8
    mpy y1,y0,b x:(r3)+,y1  ;       u^15; y1 = c15
    move b,x1 y:(r4)+,y0    ;       x1 = u^15; y0 = S
    mac y1,x1,a             ;       + c15 u^15: a = T - 1.5 S
    move y:(r4-$6),y1       ;       y1 = cc
    tfr y0,b a,x0           ;       b = S; x0 = T - 1.5 S, held
    sub x0,a                ;       what the limiter cut
    asr a
    mac x0,y1,b a,x0        ;       b = y, the first DirtySpike's
    mac x0,y1,b x:(r3)+,a y:(r4),y0 ; a = Level's knob; y0 = Level
    mac x0,y1,b             ;       b = y, nothing held
    sub y0,a                ;       x0 = y, held to -1..1
    asr #$9,a,a
    add y0,a b,x0           ;       Level, a sample on
    sub x0,b a,y1           ;       b = the part of y over 1; y1 = Level
    mpy x0,y1,a b,x1        ;       x1 = the part over 1
    mac y1,x1,a y1,y:(r4)+  ;       Level kept
    nop                     ;       the next module's word 0 goes here
    move a,x:$0             ; @out0 Out
