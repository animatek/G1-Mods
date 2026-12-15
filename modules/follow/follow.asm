; Follow (G1-Mods, frame8's variant 43): a glide on a master line. The master that comes in (a
; MasterOsc's Slv, a PLL's Mst, an LFO's) goes out lagged: every slave on Follow's Mst glides to
; each new pitch instead of jumping to it.
;   inputs 0 Mst, 1 CV        output 0 Mst
;   parameters 0 Follow, 1 CV amt
; Audio rate. The lag is a one-pole in the pitch (log) domain, so it takes as long to go up an
; interval as to come down it, at any pitch. For the master's increment T = m 2^e (m 1/2..1, e
; from clb) the pitch is V = (e + log2 m) / 64, log2 m a quintic in y = m - 1 that is exact at
; both ends of the octave (within 0.02 cent between them; continuous and rising, so no step at an
; octave). S += g (V - S), S kept in 48 bits so that a slow lag's steps add up and never stall
; (V - S is cut to 24 bits for the multiply: S stops less than a step, 0.01 cent, from V).
; Out goes T 2^(64 d), d = S - V, the way the followed pitch still has to go: when S has
; arrived d is 0 and Out is T itself, whatever the log's error. 2^(64 d): k = floor(64 d) a
; shift, 2^r of the fraction r a quartic (within 0.01 cent, exact at both ends). Held (g 0), Out
; is the old pitch within the two errors, 0.05 cent, wherever the master goes.
; g, the share of the way a sample covers, is 2^-L with L = s + F (octaves of the time; Mitchell's,
; g = (1 - F / 2) 2^-s). It is applied as the product's shift: S += ((V - S) (1 - F / 2)) 2^-s in 48
; bits, so a g of a few millionths keeps all its digits and a slow glide still gets there. Follow's
; routine sends L in eighteenths of a bit (2^18 an octave) from a table: 0 at Follow 127 (g 1: the
; master at once), (205 - Follow) / 12 octaves from 126 to 24 (1 ms to 0.36 s, 12 steps an octave),
; and below 24 more and more (1.5 s at 15, 57 s at 1). At Follow 0 it sends the hold's L, 24
; octaves: there g is 0 and the output stays where it is. CV times CV amt takes 2^23 a whole word
; off L (16 octaves for a full CV at CV amt 127, so a positive CV follows faster); L is held at 0
; below, and from the hold's up it holds too.
; X data (15 words), read in their order through (r3)+, so r3 ends past them with no tail:
; [0] CV amt, [1] L, [2] the hold's L, [3] -1, [4]-[8] the log's k4, k3, k2, k1, k0, [9] S,
; [10] S's low word, [11]-[14] the power's c2, c3, c1, c0.
; Word 0 runs in the previous module's nop slot (no a or b); there are no branches.

    move x:$0,x0            ; @in1  x0 = CV
    move x:(r3)+,y0         ;       CV amt
    mpy y0,x0,a  x:(r3)+,b  ;       a = CV amt * CV; b = L
    asl a        x:(r3)+,y0 ;       y0 = the hold's L
    sub a,b                 ;       L less the CV
    clr b iflt              ;       below 0: 0, the master at once
    cmp y0,b
    tge y0,b                ;       at the hold's or above: the hold's (s 24, F 0)
    move #$40,a             ;       1/2
    clr a ifge              ;       ... and 0 there: the output holds
    asr #$12,b,b            ;       b1 = s, b0 = F
    move b0,x0
    move b1,y1              ;       y1 = s
    move #$10,y0            ;       1/8
    macsu -y0,x0,a          ;       (1 - F / 2) / 2: macsu reads F unsigned, as 0 .. 2
    asl a        x:(r3)+,x0 ;       1 - F / 2 (or 0); x0 = -1
    move a,x1               ;       x1 = 1 - F / 2 (1 limited to the most a word holds)
; --- V = (e + log2 m) / 64
    move x:$0,a             ; @in0  a = T, the master's increment
    clb a,b                 ;       b1 = e
    normf b1,a              ;       a = m, 1/2..1
    add x0,a  x:(r3)+,y0    ;       a = y = m - 1; y0 = k4
    move a,x0               ;       x0 = y
    move x:(r3)+,a          ;       k3
    mac y0,x0,a             ;       k3 + y k4
    move a,y0
    move x:(r3)+,a          ;       k2
    mac y0,x0,a
    move a,y0
    move x:(r3)+,a          ;       k1
    mac y0,x0,a
    move a,y0
    move x:(r3)+,a          ;       k0
    mac y0,x0,a             ;       k0 + y (k1 + y (k2 + y (k3 + y k4)))
    move a,y0
    mpy y0,x0,a             ;       log2 m / 2
    asl #$11,b,b            ;       e / 64
    asr #$5,a,a             ;       log2 m / 64
    add b,a                 ;       a = V, 48 bits
; --- the lag
    move x:(r3)+,b          ;       S
    move x:(r3)+,b0
    sub b,a                 ;       a = V - S
    move a,x0
    mpy x1,x0,a             ;       (V - S) (1 - F / 2)
    normf y1,a              ;       P = g (V - S), 48 bits
    add a,b                 ;       S += P
    move b1,x:(r3-$2)
    move b0,x:(r3-$1)
    sub x0,a                ;       d = P - (V - S): S - V, after the step
; --- Out = T 2^(64 d) = T h 2^(k + 1), h = 2^r / 2 = 1/2 + p (c0 + p (c1 + p (c2 + p c3))), p = 2 r
    asr #$11,a,a            ;       a1 = k, a0 = r
    move a0,x0              ;       x0 = r, read unsigned by macsu, as p = 2 r
    not a     x:(r3)+,b     ;       a1 = -(k + 1); b = c2
    move a1,y1
    move x:(r3)+,y0         ;       c3
    macsu y0,x0,b
    move b,y0
    move x:(r3)+,b          ;       c1
    macsu y0,x0,b
    move b,y0
    move x:(r3)+,b          ;       c0
    macsu y0,x0,b
    move b,y0
    move #$40,b             ;       1/2
    macsu y0,x0,b           ;       h
    move b,y0
    move x:$0,x1            ; @in0  x1 = T
    mpy x1,y0,b             ;       T h
    normf y1,b              ;       T h 2^(k + 1)
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Mst
