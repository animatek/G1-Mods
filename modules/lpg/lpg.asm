; LPG (G1-Mods, frame8's variant 4): a vactrol low pass gate, after the Buchla 292.
;   inputs 0 In, 1 Ping, 2 CV        output 0 Out
;   parameters 0 Decay, 1 Level, 2 VCA, 3 Ring, 4 Ping
; Audio rate. The gate's amount c is Level + CV * 4, held to 0..1, and a vactrol v follows it:
; up in about 2 ms, down by Decay, slower while it is bright and quicker at the end
; (k = kshort (2 - v^4), after the LPGEnvelope of Mutable Instruments' Plaits, MIT). v opens a
; state variable lowpass (its cutoff follows v^4, so the tone falls much faster than v) and a
; VCA of its own, slower vactrol (a quarter of the fall: the loudness lingers after the tone).
; VCA sets how much of the gate is VCA: 0 a filter only, 127 filter and VCA.
; Ping: a rising edge there (a gate, a trigger, whatever its length) opens the vactrol for 3 ms
; to the Ping knob's height and strikes the filter once, which rings by Ring: with nothing at In
; the module is a plucked voice of its own. A rising CV strikes the filter too, in proportion.
; As the gate closes a little of In's top passes by the filter (Plaits' colour).
; A module costs what its dearest sample costs. Only the filter, the top that passes by and the
; VCA run every sample. The rest is four turns, one a sample, each done 24,000 times a second
; (the G1's control rate, so a trigger of one control step is always seen): 0 the ping; 1 the
; gate's amount, the ping's count, the cutoff's factor; 2 the vactrol, by four samples' worth a
; step; 3 the VCA's vactrol and gain, and how much of the top passes by. x0 is In all the way:
; no turn uses it.
; Level glides: the knob writes word 38, and word 18, the Level the code uses, moves 1/128 of the
; way to it in turn 0 (5 ms), so a knob step does not jump the gate's amount, which the vactrol
; follows up in 2 ms and whose rise strikes the filter (zipper, heard on the Key).
; X data (39 words):
; [0] this sample's turn, as its distance from the jump, [1] the ping is held (not armed),
; [2] the ping's turns left, and one (1: its last turn), [3] the gate's amount c,
; [4] the vactrol v, [5] v^4, [6] the VCA's vactrol, [7] Ping,
; [8] 0.05: the ping is armed again below it, [9] 74: 3 ms of turns, and one,
; [10] 0.25: the ping's strike,
; [11] 0.1985: a rising gate's strike, a sample (0.2 of the step, less what the step shrinks in four),
; [12] 0.01985: the vactrol's rise, four samples of 0.005, [13] Decay as kshort,
; [14] the words of this data, [15] turn 0: the next turn's distance,,
; [16] 0.1: the ping fires above it, [17] turn 1: the next turn's distance,, [18] Level,,
; [19] 0.002: the lowest cutoff, about 30 Hz,, [20] 0.4: the highest factor the filter takes,
; [21] turn 2: the next turn's distance,, [22] 1, [23] turn 3: the next turn's distance,,
; [24] 0.75,, [25] VCA,, [26] 1,, [27] 1,, [28] 0.0064 and,
; [29] 0.0016: the top that passes by is 0.0016 + 0.0064 (1 - v)^2,
; [30] the sample's stream: the cutoff's factor f,, [31] the bandpass,, [32] the lowpass,,
; [33] Ring as the filter's damping q,, [34] a rising gate's strike, a sample,, [35] 1/3,,
; [36] how much of In's top passes by,, [37] the VCA's gain, [38] Level's knob (word 18 glides to it).
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

    move x:$0,x0            ; @in0  x0 = In
    move x:(r3),a
    move a1,r1
jumpt:
    bra r1                  ;       @to t0 t1 t2 t3
; === turn 0: the ping: a rising edge starts 3 ms of open gate and strikes the bandpass once
t0:
    lua (r3+$f),r2
    move x:(r2)+,x1
    move x1,x:(r3)
    move x:(r3+$12),a       ;       Level, gliding: 1/128 of the way to the knob a turn
    move x:(r3+$26),b       ;       Level's knob
    sub a,b
    asr #$7,b,b
    add b,a
    move a,x:(r3+$12)
    move x:$0,y0            ; @in1  y0 = Ping
    tfr y0,a x:(r2)+,x1
    cmp x1,a
    bgt phigh
    move x:(r3+$8),x1
    cmp x1,a
    bgt join
    clr b
    move b,x:(r3+$1)           ;       armed again
    bra join
phigh:
    move x:(r3+$1),b           ;       held already?
    tst b
    bne join
    move x1,x:(r3+$1)          ;       held
    move x:(r3+$9),x1
    move x1,x:(r3+$2)           ;       3 ms to go
    move x:(r3+$1f),b
    move x:(r3+$a),x1
    add x1,b
    move b,x:(r3+$1f)             ;       the strike
    bra join
; === turn 1: c = Level + CV * 4, 0..1, or the ping's height while it runs; v^4; f = 0.002 + v^4 / 2, at most 0.4
t1:
    lua (r3+$11),r2
    move x:(r2)+,x1
    move x1,x:(r3)
    move x:$0,y1            ; @in2  y1 = CV
    tfr y1,b x:(r2)+,x1
    asl #$2,b,b
    add x1,b
    tst b
    clr b iflt
    move b,y0               ;       c; over 1 the move holds it
    move x:(r3+$2),a            ;       the ping's turns left, and one
    cmp #<$1,a
    ble noping
    sub #<$1,a
    move a1,x:(r3+$2)
    move x:(r3+$7),y0          ;       c = Ping
noping:
    move y0,x:(r3+$3)
    move x:(r3+$4),y0
    mpy y0,y0,a
    move a,y0
    mpy y0,y0,a x:(r2)+,x1
    move a,x:(r3+$5)
    asr a
    add x1,a
    move x:(r2)+,x1
    cmp x1,a
    tfr x1,a ifgt
    move a,x:(r3+$1e)
    bra join
; === turn 2: the vactrol: v += (c - v) k, four samples' worth
t2:
    lua (r3+$15),r2
    move x:(r2)+,x1
    move x1,x:(r3)
    move x:(r3+$4),y1
    move x:(r3+$3),b
    sub y1,b                ;       d = c - v
    bge rise
    move x:(r3+$5),y0            ;       falling: k = 4 kshort (2 - v^4)
    move x:(r2)+,a
    sub y0,a
    move a,y0               ;       1 - v^4
    move x:(r3+$d),x1
    mpy x1,y0,a
    add x1,a
    asl #$2,a,a
    move a,x1
    clr a
    move a,x:(r3+$22)            ;       and no strike
    move b,y0
    mpy x1,y0,a             ;       d k
    add y1,a
    move a,x:(r3+$4)
    bra join
rise:
    move b,y0
    move x:(r3+$b),x1          ;       rising: a strike into the bandpass, every sample of the four,
    mpy x1,y0,a
    move x:(r3+$2),b
    tst b
    beq rfull
    asr #$2,a,a             ;       the ping's last turn: one sample's worth of the four, as the code before
    cmp #<$1,b              ;       this had (its count ran out before it looked), and the count is done;
    clr b ifeq
    clr a ifgt              ;       while the ping runs, none: it gave its own
    move b1,x:(r3+$2)
rfull:
    move a,x:(r3+$22)
    move x:(r3+$c),x1
    mpy x1,y0,a             ;       d k
    add y1,a
    move a,x:(r3+$4)
    bra join
; === turn 3: the VCA's vactrol (up with v, down by kshort: a quarter of it a sample); the VCA's gain, (1 - VCA) +
;     VCA s, s = vs^2 (3 - 2 vs); how much of In's top passes by, (t^2 + (1 - t^2) h) h^3 with t = 1 - v and h = 0.2
t3:
    lua (r3+$17),r2
    move x:(r2)+,x1
    move x1,x:(r3)
    move x:(r3+$4),y0
    move x:(r3+$6),a
    sub y0,a                ;       vs - v
    clr a ifle              ;       v is over it: up at once
    move a,y1
    add y0,a
    move x:(r3+$d),x1
    mac -y1,x1,a
    move a,x:(r3+$6)
    move a,y1               ;       vs
    move y1,x1
    mpy y1,x1,a
    move a,x1               ;       vs^2
    move y1,b
    asr b
    move x:(r2)+,a
    sub b,a
    move a,y1               ;       0.75 - vs / 2
    mpy y1,x1,a
    asl #$2,a,a             ;       s
    move a,y1
    move x:(r2)+,x1
    mpy y1,x1,a x:(r2)+,b
    sub x1,b
    add a,b                 ;       the gain
    move b,x:(r3+$25)
    move x:(r2)+,b
    sub y0,b
    move b,y0               ;       t = 1 - v
    mpy y0,y0,a x:(r2)+,x1
    move a,y0
    mpy x1,y0,a x:(r2)+,b
    add a,b
    move b,x:(r3+$24)
; === the sample. The filter: lp += f bp; hp = In - lp - q bp; bp += f hp, and the strike; both rounded, y - y^3 / 3
join:
    lua (r3+$1e),r2
    move x:(r2)+,y0
    move x:(r2)+,x1
    move x:(r2),a
    mac x1,y0,a             ;       the new lp
    move a,x:(r2)+
    tfr x0,b x:(r2)+,y1        ;       In; y1 = q
    sub a,b
    mac -y1,x1,b            ;       hp
    move b,y1
    tfr x1,b x:(r2)+,x1      ;       bp; x1 = the strike
    add x1,b
    mac y1,y0,b             ;       the new bp
    move a,x1               ;       x1 = the new lp
    move b,y0
    mpy y0,y0,a
    move a,y1
    mpy y1,y0,a x:(r2)+,y1
    move a,y0
    mac -y1,y0,b            ;       bp - bp^3 / 3
    move b,x:(r3+$1f)
    move x1,y0
    mpy y0,y0,a
    move a,y0
    mpy x1,y0,a
    move a,y0
    tfr x1,b
    mac -y1,y0,b            ;       the lowpass, rounded the same
; --- In's top past the filter as the gate closes: out = lp + bleed (In - lp); then the VCA
    tfr x0,a x:(r2)+,y1
    sub b,a
    move a,y0
    mac y1,y0,b x:(r2)+,y1
    move b,x1
    mpy y1,x1,b             ;       Out
    move r3,a
    move x:(r3+$e),x0
    add x0,a
    move a1,r3
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
