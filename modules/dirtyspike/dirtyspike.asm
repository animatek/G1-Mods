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
; of the way to it each sample (5 ms at 96 kHz), so a knob step does not jump the wave.
; The two spikes' q^15 are made side by side, one in a and one in b, which is why the triangle comes last:
; a holds -1.5 S while T is added to it, the same sums in the same order of exact 56-bit adds as before.
; X data (31 words), in the order the code meets them, many read in the parallel move of an instruction that
; computes; r3 walks through them:
; [0] Drive's knob, [1] g (gliding), [2] Shape's knob (s / 4), [3] Shape (gliding), [4] CV amt, [5] 1
; ($7FFFFF), [6] Angle's knob (a / 4), [7] Angle (gliding), [8] Angle amt, [9] -1 ($800000), [10] u1, [11] -L1
; and [12] the step (the last sample's, kept), [13] DM64 (DUMIN / 64), [14-17] the reciprocal's c3, c2, c1, c0,
; [18] CE (EPS0 / DUMIN / 4), [19] -1, [20] EPS0 - 1, [21] 1/64, [22] -1, [23] -K, [24] 1, [25-28] c1, c3, c7,
; c15, [29] Level's knob, [30] Level (gliding).
; Y data (6 words, written before they are read each sample): [0] cc, [1] alpha, [2] v-, [3] v+, [4] E2,
; [5] vk+ then S. u waits in r1 (audio rate: Clavia's sample interrupt does not run inside the audio code).
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or after it.

    move x:$0,x0            ; @in0  x0 = In
    move x:(r3)+,a          ;       Drive's knob (g)
    move x:(r3),y0          ;       g (gliding)
    sub y0,a
    asr #$9,a,a
    add y0,a                ;       g, a sample on
    move a,x:(r3)+ a,y0     ;       kept; y0 = g
    mpy y0,x0,b x:(r3)+,a   ;       In g; a = Shape's knob
    asl #$4,b,b             ;       In g 16
; --- Shape glides: g += (knob - g) / 512
    move x:(r3),y0          ;       Shape
    sub y0,a b,x0           ;       x0 = u, held to -1..1 (the limiter)
    asr #$9,a,a
    add y0,a                ;       a = Shape, a sample on
    move a,x:(r3)+          ;       kept
; --- s / 4 = Shape + CV amt * CV; t = 2 s and cc = 2 s - 1, each held to 0..1; alpha = t^2
    move x:$0,y1            ; @in1  y1 = CV
    move x:(r3)+,x1         ;       x1 = CV amt
    mac y1,x1,a x:(r3)+,x1  ;       s / 4; x1 = 1
    asl #$3,a,a             ;       2 s
    clr a iflt
    move a,y0               ;       y0 = t, at most 1 (the limiter)
    sub x1,a                ;       2 s - 1
    clr a iflt
    mpy y0,y0,b a,y1        ;       b = alpha; y1 = cc, at most 1 (the limiter)
    move y1,y:(r4)+         ;       Y[0] = cc
; --- Angle glides as Shape; -L = 1 - 2 a, a / 4 = Angle + Angle amt * Angle CV
    move x:(r3)+,a b,y1     ;       Angle's knob; y1 = alpha
    move x:(r3),x1          ;       Angle
    sub x1,a y1,y:(r4)+     ;       Y[1] = alpha
    asr #$9,a,a
    add x1,a
    move a,x:(r3)+          ;       kept
    move x:$0,x1            ; @in2  x1 = Angle CV
    move x:(r3)+,y0         ;       y0 = Angle amt
    mac x1,y0,a x:(r3)+,y0  ;       a / 4; y0 = -1
    asl #$3,a,a             ;       2 a
    neg a
    sub y0,a                ;       1 - 2 a = -L
; --- v+ = 1 - |u - L| and v- = 1 - |u + L|, at least 0 (the first DirtySpike's v, v- with its sign turned)
    tfr x0,b a,x1           ;       b = u; x1 = -L, held to -1..1 (the limiter)
    tfr x0,a x0,r1          ;       a = u; r1 = u, for the triangle
    sub x1,b                ;       u + L
    add x1,a                ;       u - L
    abs b
    abs a
    add y0,b                ;       |u + L| - 1
    add y0,a                ;       |u - L| - 1
    neg b
    clr b iflt              ;       b = v-
    neg a b,y:(r4)+         ;       Y[2] = v-
    clr a iflt              ;       a = v+
; --- the step: max(|u - u1| + |L - L1|, the same a sample ago); m = max(alpha step, DM64)
    move x:(r3),b           ;       u1
    sub x0,b x0,x:(r3)+     ;       u1 - u; u1 = u, kept
    abs b a,y:(r4)          ;       |u - u1|; Y[3] = v+
    move x:(r3),a           ;       L1 (kept as -L)
    sub x1,a x1,x:(r3)+     ;       L1 - -L; L1 = -L, kept
    abs a
    add b,a x:(r3),b        ;       a = the step now; b = a sample ago's
    cmp b,a a,x:(r3)+       ;       kept (held to 1)
    tfr b,a iflt            ;       a = step
    move a,y0               ;       y0 = step, at most 1 (the limiter)
    mpy y1,y0,a x:(r3)+,y0  ;       alpha step; y0 = DM64
    cmp y0,a x:(r3)+,y1     ;       y1 = c3
    tfr y0,a iflt           ;       a = m
    move a,x0               ;       x0 = m
; --- rho = r / 64 = DM64 / m: m = x 2^e (x 1/2..1, e from clb), rho = C1 y 2^-(e + 8), C1 y = C1 / (2 x) a
;     cubic in x (within 0.18 %, the same at both ends of an octave, so no step between)
    clb a,b                 ;       b1 = e
    normf b1,a              ;       a = x
    move x:(r3)+,a a,y0     ;       a = c2; y0 = x
    mac y1,y0,a
    move x:(r3)+,a a,y1     ;       a = c1
    mac y1,y0,a
    move x:(r3)+,a a,y1     ;       a = c0
    mac y1,y0,a             ;       C1 y
    add #<$8,b              ;       b1 = e + 8
    normf b1,a              ;       a = rho
; --- e - 1 = min(EPS0, m EPS0 / DUMIN) - 1; rhoM = max(rho, 1/64); G = 64 (rhoM - rho) = max(0, 1 - r);
;     p = min(1, 16 (1 - |L|)); PG = p G; E2 = e - 1 + PG = e - k; PIE = p rhoM K (K = 32 / EPS0 / 2^11)
    move x:(r3)+,y0         ;       y0 = CE (EPS0 / DUMIN / 4)
    mpy y0,x0,b x:(r3)+,y0  ;       m CE; y0 = -1
    asl #$2,b,b
    add y0,b x:(r3)+,y0     ;       m EPS0 / DUMIN - 1; y0 = EPS0 - 1
    cmp y0,b
    tfr y0,b ifgt           ;       b = e - 1
    move x:(r3)+,x0 b,y0    ;       x0 = 1/64; y0 = e - 1
    tfr a,b                 ;       b = rho
    cmp x0,a
    tfr x0,a iflt           ;       a = rhoM
    sub a,b a,x0            ;       b = rho - rhoM; x0 = rhoM
    asl #$6,b,b             ;       b = -G
    tfr x1,a b,x1           ;       a = -L; x1 = -G
    abs a x:(r3)+,y1        ;       |L|; y1 = -1
    add y1,a                ;       |L| - 1 (0 at the top exactly)
    asl #$4,a,a             ;       16 (|L| - 1)
    move a,y1               ;       y1 = -p, at least -1 (the limiter)
    mpy y1,x1,a             ;       PG
    tfr a,b a,x1            ;       b = PG; x1 = PG
    add y0,b                ;       b = E2
    mpy x0,y1,a x:(r3)+,x0  ;       -p rhoM; x0 = -K
    move a,y0
    mpy y0,x0,a b,y1        ;       p rhoM K; y1 = E2
; --- each side: X = PG v; W = max(0, v - X + E2) = max(0, e - z), z = k (1 - v); W2 = W p ie / 2;
;     vk = max(0, v - X + PG - W W2) = max(0, 1 - z - p W^2 / (2 eps)): at the top (p = 0) v itself
    move a,x0 y:(r4)+,y0    ;       x0 = PIE; y0 = v+
    tfr y0,a b,y:(r4)+      ;       a = v+; Y[4] = E2; b = E2 still
    mac -x1,y0,a            ;       v - X
    add a,b                 ;       e - z
    clr b iflt              ;       W
    add x1,a b,y0           ;       v - X + PG; y0 = W
    mpy y0,x0,b             ;       W PIE
    asl #$b,b,b             ;       W2
    move b,y1
    mac -y1,y0,a            ;       vk+, not yet held
    clr a iflt              ;       a = vk+
    move y:(r4-$3),y0       ;       y0 = v-
    tfr y0,b a,y:(r4)-      ;       b = v-; Y[5] = vk+
    mac -x1,y0,b y:(r4)+,a  ;       v - X; a = E2
    add b,a                 ;       e - z
    clr a iflt              ;       W
    add x1,b a,y0           ;       v - X + PG; y0 = W
    mpy y0,x0,a             ;       W PIE
    asl #$b,a,a             ;       W2
    move a,y1
    mac -y1,y0,b            ;       vk-, not yet held
    clr b iflt              ;       b = vk-
    move y:(r4),x0          ;       x0 = vk+
; --- q = 1 - alpha + alpha vk^2, for each
    move y:(r4-$4),y1       ;       y1 = alpha
    mpy x0,x0,a b,y0        ;       a = vk+^2; y0 = vk-
    mpy y0,y0,b a,x1        ;       b = vk-^2; x1 = vk+^2
    mpy y1,x1,a b,x1        ;       a = alpha vk+^2; x1 = vk-^2
    mpy y1,x1,b x:(r3)+,x0  ;       b = alpha vk-^2; x0 = 1
    sub y1,a
    sub y1,b
    add x0,a                ;       a = q+
    add x0,b a,y0           ;       b = q-; y0 = q+
; --- q^15 of each, side by side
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
    move b,x0               ;       x0 = q-^8
    move y:(r4-$3),y0       ;       y0 = v-
    mpy x0,y1,b             ;       q-^15
    move y:(r4-$2),x0       ;       x0 = v+
    mpy x1,x0,a b,x1        ;       a = F(v+); x1 = q-^15
    mpy x1,y0,b             ;       b = F(v-)
    sub b,a                 ;       a = S
; --- -1.5 S, and S kept for the end
    tfr a,b a,y:(r4)        ;       b = S; Y[5] = S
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
    mac y1,x1,a             ;       + c15 u^15: a = T - 1.5 S
    move y:(r4-$6),y1       ;       y1 = cc
; --- y = S + cc (T - 1.5 S), as the first DirtySpike made it, and what its limiter cut added back
    tfr x0,b a,x0           ;       b = S; x0 = T - 1.5 S, held to -1..1
    mac x0,y1,b             ;       b = y, the first DirtySpike's
    sub x0,a                ;       what the limiter cut (0 below 1: the rest of a word, which moves as 0)
    asr a
    move a,x0
    mac x0,y1,b x:(r3)+,a   ;       a = Level's knob
    mac x0,y1,b x:(r3),x1   ;       b = y, nothing held; x1 = Level
; --- the level, Level gliding as Shape; the part of y over 1 added on its own
    sub x1,a
    asr #$9,a,a
    add x1,a
    move a,x:(r3)+ a,y1     ;       y1 = Level, kept; r3 -> past the data
    move b,x0               ;       y, held to -1..1
    sub x0,b
    move b,x1               ;       the part over 1 (0 below)
    mpy x0,y1,b
    mac y1,x1,b
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
