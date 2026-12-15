; Follow (G1-Mods, frame8's variant 43): a glide on a master line. The master that comes in (a
; MasterOsc's Slv, a PLL's Mst, an LFO's) goes out lagged: every slave on Follow's Mst glides to
; each new pitch instead of jumping to it.
;   inputs 0 Mst, 1 CV        output 0 Mst
;   parameters 0 Follow, 1 CV amt
; Audio rate. The lag is a one-pole in the pitch (log) domain, so it takes as long to go up an
; interval as to come down it, at any pitch. For the master's increment T = m 2^e (m 1/2..1, e
; from clb) the pitch is V = (e + log2 m) / 64, log2 m a cubic in y = m - 1 that is exact at both
; ends of the octave (within 1.1 cents between them; continuous and rising, so no step at an
; octave). S += g (V - S), S kept in 48 bits so that a slow lag's steps add up and never stall
; (V - S is cut to 24 bits for the multiply: S stops less than a step, 0.01 cent, from V).
; Out goes T 2^(64 d), d = S - V, the way the followed pitch still has to go: when S has
; arrived d is 0 and Out is T itself, whatever the log's error. 2^(64 d): k = floor(64 d) a
; shift, 2^r of the fraction r a cubic (within 0.25 cent, exact at both ends).
; g, the share of the way a sample covers, is 2^-L with L = s + F (octaves of the time; Mitchell's,
; g = (1 - F / 2) 2^-s). Follow's routine sends L in eighteenths of a bit (2^18 an octave): 0 at
; Follow 127 (g 1: the master at once), else (205 - Follow) / 12 octaves, a time constant from
; 1 ms at 126 to 1.45 s at 0, 12 steps an octave. CV times CV amt takes 2^23 a whole word off L:
; 16 octaves for a full CV at CV amt 127, so a positive CV follows faster. L is held between 0
; and Follow 0's.
; X data (12 words), read in their order through (r3)+, so r3 ends past them with no tail:
; [0] CV amt, [1] L, [2] L at Follow 0, [3] -1, [4] [5] [6] the log's k2, k1, k0, [7] S,
; [8] S's low word, [9] [10] [11] the power's c1, c2, c0.
; Word 0 runs in the previous module's nop slot (no a or b); there are no branches.

    move x:$0,x1            ; @in0  x1 = T, the master's increment
    move x:$0,x0            ; @in1  x0 = CV
    move x:(r3)+,y0         ;       CV amt
    mpy y0,x0,a  x:(r3)+,b  ;       a = CV amt * CV; b = L
    asl a        x:(r3)+,y1 ;       y1 = the most
    sub a,b                 ;       L less the CV
    clr b iflt              ;       below 0: 0, the master at once
    cmp y1,b
    tgt y1,b                ;       above Follow 0's: Follow 0's
    asr #$12,b,b            ;       b1 = s, b0 = F
    move b0,x0
    move b1,y1              ;       y1 = s
    move #$40,b             ;       1/2
    move #$10,y0            ;       1/8
    macsu -y0,x0,b          ;       (1 - F / 2) / 2: macsu reads F unsigned, as 0 .. 2
    normf y1,b
    asl b        x:(r3)+,x0 ;       g = (1 - F / 2) 2^-s, 1 at L = 0; x0 = -1
; --- V = (e + log2 m) / 64
    tfr x1,a  b,y1          ;       a = T; y1 = g (1 limited to the most a word holds)
    clb a,b                 ;       b1 = e
    normf b1,a              ;       a = m, 1/2..1
    add x0,a  x:(r3)+,y0    ;       a = y = m - 1; y0 = k2
    move a,x0               ;       x0 = y
    move x:(r3)+,a          ;       k1
    mac y0,x0,a             ;       k1 + y k2
    move a,y0
    move x:(r3)+,a          ;       k0
    mac y0,x0,a             ;       k0 + y (k1 + y k2)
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
    mac x0,y1,b             ;       S += g (V - S)
    move b1,x:(r3-$2)
    move b0,x:(r3-$1)
    neg a
    mac x0,y1,a             ;       d = g (V - S) - (V - S): S - V, after the step
; --- Out = T 2^(64 d) = T h 2^(k + 1), h = 2^r / 2 = 1/2 + p (c0 + p (c1 + p c2)), p = 2 r
    asr #$11,a,a            ;       a1 = k, a0 = r
    move a0,x0              ;       x0 = r, read unsigned by macsu, as p = 2 r
    not a     x:(r3)+,b     ;       a1 = -(k + 1); b = c1
    move a1,y1
    move x:(r3)+,y0         ;       c2
    macsu y0,x0,b
    move b,y0
    move x:(r3)+,b          ;       c0
    macsu y0,x0,b
    move b,y0
    move #$40,b             ;       1/2
    macsu y0,x0,b           ;       h
    move b,y0
    mpy x1,y0,b             ;       T h
    normf y1,b              ;       T h 2^(k + 1)
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Mst
