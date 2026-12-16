; DirtySpike B (G1-Mods, frame8's variant 44): DirtySpike with a cheaper protection for a moved spike, to compare
; with it side by side. The same inputs, output, parameters and sound at the top of Angle; only the way a spike
; moved off the peak is kept from aliasing differs.
;   inputs 0 In, 1 CV, 2 Angle CV        output 0 Out
;   parameters 0 Shape, 1 CV amt, 2 Level, 3 Angle, 4 Angle amt, 5 Drive
; The float reference is tools/dirtyspike_b_model.py in the work repo (spike_b(), on dirtyspike_aa_model's shape()).
; - Drive, Shape, Angle, the two spikes S = F(u - L) - F(u + L) with F(d) = v q^15, v = max(0, 1 - |d|),
;   q = (1 - alpha) + alpha vk^2, the triangle T and the mix y = S + cc (T - 1.5 S), Level: DirtySpike's, in the
;   same exact sums, so at Angle 127 the output is the first DirtySpike's word for word.
; - The protection (B's): vk = max(0, 1 - h(d)), h Huber's smooth |d|: |d| from e on, (d^2 + e^2) / (2 e) below
;   it, i.e. h = |d| + w^2 / (2 e) with w = max(0, e - |d|). Written in v: w = max(0, v + E1), E1 = e - 1, and
;   vk = v - w s with s = min(1, w r), r = 1/(2e) (s never over 1, so vk is never under 1 - e, and e is held to 1).
;   e = p stepP2, stepP2 = max(2 (|u - u1| + |L - L1|), stepP2 (1 - 1/32)) (a peak follower of twice the wave's
;   step a sample, held to 1; 1/32 and not the model's 1/2048, which held a saw's jump over the whole period), p = min(1, 16 (1 - |L|)): 0 at the top, where E1 = -1, w = 0 and vk = v exactly.
;   r = 256 R, R from a Newton step a sample, R <- R (2 - 512 e R), held to 1/256..1 (r 1..256: e's floor is
;   2^-9, under which the tip is hardly rounded): no division. The Huber uses the R of the sample before.
; Angle's word is tau / 512, tau = 1/8 - a / 4, made by the 68k (negated, so that -L = 8 (tau - Angle amt CV) comes
; out of one shift, held to -1..1 by the move that takes it); it glides as Drive's (an add and a mac). Shape's and
; Level's glide as DirtySpike's (a sub, a shift, an add: the first DirtySpike's words depend on where they stop).
; Written for the DSP56300's pipeline: no move reads an accumulator the instruction before wrote, no address
; register is written by a move (NOTES.md, "Pipeline stalls"); the two sides, or two independent chains, take turns.
; X data (22 words), in the order the code meets them; r3 walks through them:
; [0] Drive's knob / 512, [1] 1/512, [2] Shape's knob (s / 4), [3] CV amt, [4] 1, [5] Angle's word (tau / 512),
; [6] 1/512, [7] Angle amt, [8] alpha, [9] v-, [10] v+ (written each sample, read back through r1), [11] u1,
; [12] -L1, [13] 1 - 1/2048, [14] stepP2, [15] 1/256, [16] 1, [17-20] c1, c3, c7, c15, [21] Level's knob.
; Y data (5 words): [0] g, [1] Shape, [2] tau (the glides' states), [3] R, [4] Level.
; r1 walks back over alpha, v- and v+ and on to u, then keeps S; r2 keeps cc. Both are free in audio-rate code
; (NOTES.md). 135 cycles, none of them a stall (tools/dspstall.py).
; Word 0 runs in the previous module's nop slot (no a or b); no branch.

    move x:$0,y1            ; @in0  y1 = In
    move x:(r3)+,a y:(r4)+,y0 ;     a = Drive/512 (X0); y0 = g (Y0)
    add y0,a x:(r3)+,x1     ;       x1 = 1/512 (X1)
    mac -x1,y0,a x:(r3)+,b y:(r4)-,y0 ; a = g'; b = Shape knob (X2); y0 = s (Y1)
    sub y0,b x:(r3)+,x1     ;       x1 = CV amt (X3)
    asr #$9,b,b
    add y0,b a,x0 a,y:(r4)+ ;       b = s'; x0 = g'; Y0 = g'
    mpy x0,y1,a x:$0,y0     ; @in1  a = In g'; y0 = CV
    mac x1,y0,b x:(r3)+,x1 b,y:(r4)+ ; b = s/4; x1 = 1 (X4); Y1 = s'
    asl #$4,a,a             ;       u
    asl #$3,b,b             ;       2 s
    clr b iflt
    move a,x0 y:(r4),y1     ;       x0 = u; y1 = A (Y2)
    sub x1,b x:(r3)+,a b,y0 ;       2 s - 1; a = Angle's word (X5); y0 = t
    clr b iflt              ;       cc
    add y1,a x:(r3)+,x1     ;       x1 = 1/512 (X6)
    mac -y1,x1,a x:(r3)+,x1 ;       a = tau'; x1 = Angle amt (X7)
    mpy y0,y0,b b,y1        ;       b = alpha; y1 = cc
    move x:$0,y0            ; @in2  y0 = Angle CV
    mac -x1,y0,a b,x1 a,y:(r4)+ ;   1/8 - a/4; x1 = alpha; Y2 = tau'
    asl #$3,a,a             ;       -L = 1 - 2 a
; v+- (b: u + L, a: u - L)
    tfr x0,b x1,x:(r3)+     ;       b = u; X8 = alpha
    tfr x0,a a,x1           ;       a = u; x1 = -L
    sub x1,b r3,r1          ;       r1 = X9
    add x1,a y1,r2          ;       r2 = cc
    abs b #$80,y0           ;       y0 = -1
    abs a
    neg b
    neg a
    sub y0,b
    clr b iflt              ;       v-
    sub y0,a
    clr a iflt              ;       v+
; the step, p, e, Newton
    tfr x0,b b,x:(r3)+      ;       b = u; X9 = v-
    tfr x1,a a,x:(r3)+      ;       a = -L; X10 = v+
    abs a x:(r3),y1         ;       |L|; y1 = u1 (X11)
    sub y1,b x0,x:(r3)+     ;       u - u1; X11 = u
    add y0,a x:(r3),y1      ;       |L| - 1; y1 = -L1 (X12)
    abs b x1,x:(r3)+        ;       |du|; X12 = -L
    asl #$4,a,a             ;       -p
    move x:(r3)+,x0 y:(r4),y0 ;     x0 = DEC (X13); y0 = R' (Y3)
    tfr y1,a a,y1           ;       a = -L1; y1 = -p
    sub x1,a x:(r3),x1      ;       x1 = stepP2 (X14)
    abs a
    add b,a                 ;       the step
    mpy x1,x0,b             ;       stepP2 DEC
    asl a                   ;       2 step
    max a,b                 ;       b = stepP2
    mpy -y1,y0,a y1,x1      ;       p R'; x1 = -p
    move b,x:(r3)+ b,y1     ;       X14 = stepP2; y1 = stepP2
    mpy -y1,x1,b a,x0       ;       e = p stepP2; x0 = p R'
    mpy x0,y1,a #$80,x1     ;       e R'; x1 = -1
    add x1,b                ;       E1 = e - 1
    asl #$7,a,a             ;       G4
    tfr y0,b b,x1           ;       b = R'; x1 = E1
    asr b a,y1              ;       R'/2; y1 = G4
    mac -y1,y0,b x:(r3)+,a  ;       R'/2 - R' G4; a = RMIN (X15)
    asl #$2,b,b             ;       R' (2 - g)
    max a,b x:(r1)+,a       ;       b = R' new; a = v- (X9)
; Huber, both sides (R' a sample old)
    add x1,a                ;       v- + E1
    clr a iflt              ;       w-
    move x:(r1),b b,y:(r4)+ ;       b = v+ (X10); Y3 = R' new
    add x1,b a,y1           ;       v+ + E1; y1 = w-
    clr b iflt              ;       w+
    mpy y1,y0,a             ;       w- R'
    move b,x1               ;       x1 = w+
    mpy x1,y0,b             ;       w+ R'
    asl #$8,b,b             ;       s+
    asl #$8,a,a             ;       s-
    move x:(r1)-,b b,y0     ;       b = v+; y0 = s+
    mac -x1,y0,b a,x0       ;       vk+; x0 = s-
    move x:(r1)-,a          ;       a = v-
    mac -x0,y1,a            ;       vk-
; q
    move x:(r1)+,x1 b,y0    ;       x1 = alpha (X8); y0 = vk+
    mpy y0,y0,b a,x0        ;       vk+^2; x0 = vk-
    mpy x0,x0,a x:(r3)+,y1  ;       vk-^2; y1 = 1 (X16)
    tfr y1,b b,y0           ;       b = 1; y0 = vk+^2
    sub x1,b a,x0           ;       1 - alpha; x0 = vk-^2
    tfr b,a
    mac x1,y0,b             ;       q+ (P)
    mac x1,x0,a             ;       q- (M)
    move b,y0               ;       y0 = P
    mpy y0,y0,b a,x0        ;       P^2; x0 = M
    mpy x0,x0,a y0,x1       ;       M^2; x1 = P
    move b,y0               ;       y0 = P^2
    mpy x1,y0,b x0,y1       ;       P^3; y1 = M
    mpy y0,y0,a a,x0        ;       P^4; x0 = M^2
    mpy x0,y1,b b,x1        ;       M^3; x1 = P^3
    mpy x0,x0,a a,y0        ;       M^4; y0 = P^4
    mpy x1,y0,b b,y1        ;       P^7; y1 = M^3
    mpy y0,y0,a a,x0        ;       P^8; x0 = M^4
    mpy x0,y1,b b,x1        ;       M^7; x1 = P^7
    mpy x0,x0,a a,y0        ;       M^8; y0 = P^8
    mpy x1,y0,b b,y1        ;       P^15; y1 = M^7
    move x:(r1)+,x0 a,y0    ;       x0 = v- (X9); y0 = M^8
    mpy y1,y0,a b,x1        ;       M^15; x1 = P^15
    move x:(r1)+,y1         ;       y1 = v+ (X10)
    mpy y1,x1,b a,y0        ;       F+; y0 = M^15
    mac -y0,x0,b x:(r1)+,x0 ;       S; x0 = u (X11)
; the triangle: T - 1.5 S in a (exact sums, in any order)
    tfr b,a x:(r3)+,y1      ;       a = S; y1 = c1
    addr b,a b,x1           ;       a = 1.5 S; x1 = S, held
    mpy x0,x0,b x1,r1       ;       u^2; r1 = S
    mac -x0,y1,a x:(r3)+,x1 ;       1.5 S - c1 u; x1 = c3
    neg a b,y0              ;       c1 u - 1.5 S; y0 = u^2
    mpy y0,x0,b r2,y1       ;       u^3; y1 = cc
    nop
    mpy y0,y0,b b,x0        ;       u^4; x0 = u^3
    mac x1,x0,a x:(r3)+,x1  ;       + c3 u^3; x1 = c7
    move b,y0               ;       y0 = u^4
    mpy y0,x0,b             ;       u^7
    nop
    mpy y0,y0,b b,x0        ;       u^8; x0 = u^7
    mac x1,x0,a x:(r3)+,x1  ;       + c7 u^7; x1 = c15
    move b,y0               ;       y0 = u^8
    mpy y0,x0,b             ;       u^15
    nop
    move b,x0 y:(r4),y0     ;       x0 = u^15; y0 = Level (Y4)
    mac x1,x0,a x:(r3)+,b   ;       + c15 u^15: a = T - 1.5 S; b = Level's knob
    sub y0,b
    asr #$9,b,b
    add y0,b a,x0           ;       b = Level, a sample on; x0 = T - 1.5 S, held
    sub x0,a                ;       what the limiter cut
    asr a b,x1 b,y:(r4)+    ;       x1 = Level; Level kept
    move r1,b               ;       b = S
    mac x0,y1,b a,x0        ;       S + cc held; x0 = cut / 2
    mac x0,y1,b
    mac x0,y1,b             ;       y
    nop
    move b,x0               ;       x0 = y, held
    sub x0,b                ;       the part over 1
    mpy x1,x0,a
    move b,y0
    mac x1,y0,a             ;       Out
    nop                     ;       the next module's word 0 goes here
    move a,x:$0             ; @out0 Out
