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
; cutoff's factor, the gate's amount, the ping's count; 2 the vactrol, by four samples' worth a
; step; 3 the VCA's vactrol and gain, and how much of the top passes by. x0 is In all the way:
; no turn uses it.
; Level glides: the knob writes LEVELK, and LEVEL, the Level the code uses, moves 1/128 of the
; way to it in turn 0 (5 ms), so a knob step does not jump the gate's amount, which the vactrol
; follows up in 2 ms and whose rise strikes the filter (zipper, heard on the Key).
; A cycle an instruction, 2 for a move by displacement, 3 for a lua (83 on the dearest sample; 96
; before 2026-12-15, the same words out): each turn's words lie in the order it meets them and are
; read through r2, most of them in the parallel move of an instruction that computes; a word a turn
; reads and then writes stays under r2 meanwhile; a word another turn owns is read by displacement.
; The sample's words are the last, read through r3 itself, which so ends past the data.
; X data (38 words):
; [0] this sample's turn, as its distance from the jump;
; turn 0: [1] the next turn's distance, [2] Level's knob, [3] 0.1: the ping fires above it,
;   [4] the ping is held (not armed; the LED), [5] 74: 3 ms of turns, and one, [6] 0.25: the ping's
;   strike, [7] 0.05: the ping is armed again below it;
; turn 1: [8] the next turn's distance, [9] 0.002: the lowest cutoff, about 30 Hz, [10] v^4,
;   [11] 0.4: the highest factor the filter takes, [12] Level (gliding), [13] the ping's turns left,
;   and one (1: its last turn), [14] Ping;
; turn 2: [15] the next turn's distance, [16] 0.1985: a rising gate's strike, a sample (0.2 of the
;   step, less what the step shrinks in four), [17] the vactrol v, [18] 0.01985: the vactrol's rise,
;   four samples of 0.005, [19] 1;
; turn 3: [20] the next turn's distance, [21] Decay as kshort, [22] the VCA's vactrol, [23] 0.75,
;   [24] VCA, [25] 1, [26] 1, [27] 0.0064 and [28] 0.0016: the top that passes by is 0.0016 +
;   0.0064 (1 - v)^2;
; [29] the gate's amount c;
; the sample: [30] the cutoff's factor f, [31] the bandpass, [32] the lowpass, [33] Ring as the
;   filter's damping q, [34] a rising gate's strike, a sample, [35] 1/3, [36] how much of In's top
;   passes by, [37] the VCA's gain.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 109 -> 99 cycles on the chip's dearest way (83 ->
; 80 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,x0            ; @in0  x0 = In
    move x:(r3),r1
jumpt:
    bra r1                  ;       @to t0 t1 t2 t3
; === turn 0: Level's glide; the ping: a rising edge starts 3 ms of open gate and strikes the bandpass once
t0:
    lua (r3+$1),r2
    move x:(r3+$c),a        ;       Level, gliding: 1/128 of the way to the knob a turn
    move x:(r2)+,x1
    move x:(r2)+,b          ;       Level's knob
    sub a,b  x:$0,y0        ; @in1  y0 = Ping
    asr #$7,b,b
    add b,a
    move x1,x:(r3)
    move a,x:(r3+$c)
    tfr y0,a  x:(r2)+,x1
    cmp x1,a
    bgt phigh
    move x:(r3+$7),x1
    cmp x1,a
    bgt join
    clr b
    move b,x:(r2)           ;       armed again
    bra join
phigh:
    move x:(r2),b           ;       held already?
    tst b
    bne join
    move x1,x:(r2)+         ;       held
    move x:(r2)+,x1
    move x1,x:(r3+$d)       ;       3 ms to go
    move x:(r2)+,b
    move x:(r3+$1f),x1
    add x1,b
    move b,x:(r3+$1f)       ;       the strike
    bra join
; === turn 1: v^4; f = 0.002 + v^4 / 2, at most 0.4; c = Level + CV * 4, 0..1, or the ping's height while it runs
t1:
    lua (r3+$8),r2
    move x:(r3+$11),y0      ;       v
    mpy y0,y0,a
    move x:(r2)+,x1
    move x1,x:(r3) a,y0
    mpy y0,y0,a  x:(r2)+,x1
    asr a  a,x:(r2)+        ;       v^4 kept (a before the shift)
    add x1,a  x:(r2)+,x1
    cmp x1,a  x:$0,y1       ; @in2  y1 = CV
    tfr x1,a ifgt
    tfr y1,b  x:(r2)+,x1    ;       x1 = Level
    asl #$2,b,b
    add x1,b
    clr b iflt
    move a,x:(r3+$1e)       ;       f
    move x:(r2),a b,y0      ;       c; over 1 the move holds it; the ping's turns left, and one
    cmp #<$1,a
    ble noping
    sub #<$1,a
    move a1,x:(r2)+
    move x:(r2),y0          ;       c = Ping
noping:
    move y0,x:(r3+$1d)
    bra join
; === turn 2: the vactrol: v += (c - v) k, four samples' worth
t2:
    lua (r3+$f),r2
    move x:(r3+$1d),b
    move x:(r2)+,x1
    move x1,x:(r3)
    move x:(r2)+,x1         ;       a rising gate's strike (for a rise)
    move x:(r2)+,y1         ;       v
    sub y1,b                ;       d = c - v
    bge rise
    move x:(r3+$a),y0       ;       falling: k = 4 kshort (2 - v^4)
    move x:(r3+$13),a
    sub y0,a
    move x:(r3+$15),x1
    move a,y0               ;       1 - v^4
    mpy x1,y0,a
    add x1,a
    asl #$2,a,a
    move b,y0
    clr a a,x1
    move a,x:(r3+$22)       ;       and no strike
    mpy x1,y0,a             ;       d k
    add y1,a
    move a,x:(r3+$11)
    bra join
rise:
    move b,y0
    mpy x1,y0,a  x:(r2)+,x1 ;       rising: a strike into the bandpass, every sample of the four; x1 = the rise
    move x:(r3+$d),b
    tst b
    beq rfull
    asr #$2,a,a             ;       the ping's last turn: one sample's worth of the four, as the code before
    cmp #<$1,b              ;       this had (its count ran out before it looked), and the count is done;
    clr b ifeq
    clr a ifgt              ;       while the ping runs, none: it gave its own
    move b1,x:(r3+$d)
rfull:
    move a,x:(r3+$22)
    mpy x1,y0,a             ;       d k
    add y1,a
    move a,x:(r3+$11)
    bra join
; === turn 3: the VCA's vactrol (up with v, down by kshort: a quarter of it a sample); the VCA's gain, (1 - VCA) +
;     VCA s, s = vs^2 (3 - 2 vs); how much of In's top passes by, (t^2 + (1 - t^2) h) h^3 with t = 1 - v and h = 0.2
t3:
    lua (r3+$14),r2
    move x:(r3+$11),y0      ;       v
    move x:(r2)+,x1
    move x1,x:(r3)
    move x:(r2)+,x1         ;       kshort
    move x:(r2),a
    sub y0,a                ;       vs - v
    clr a ifle              ;       v is over it: up at once
    add y0,a a,y1
    mac -y1,x1,a
    move a,y1               ;       vs
    move y1,x1
    mpy y1,x1,a  a,x:(r2)+  ;       vs kept (a before the mpy); vs^2
    move a,x1
    tfr y1,b  x:(r2)+,a
    asr b
    sub b,a
    move a,y1               ;       0.75 - vs / 2
    mpy y1,x1,a  x:(r2)+,x1 ;       x1 = VCA
    asl #$2,a,a             ;       s
    move a,y1
    mpy y1,x1,a  x:(r2)+,b
    sub x1,b
    add a,b  x:(r2)+,a      ;       the gain; a = 1
    sub y0,a
    move b,x:(r3+$25)
    move a,y0               ;       t = 1 - v
    mpy y0,y0,a  x:(r2)+,x1
    move a,y0
    mpy x1,y0,a  x:(r2)+,b
    add a,b
    move b,x:(r3+$24)
; === the sample. The filter: lp += f bp; hp = In - lp - q bp; bp += f hp, and the strike; both rounded, y - y^3 / 3
join:
    lua (r3+$1e),r3         ;       r3 at the sample's words, the last of the data
    move x:(r3)+,y0
    move x:(r3)+,x1
    move x:(r3),a
    mac x1,y0,a             ;       the new lp
    tfr x0,b  a,x:(r3)+     ;       In
    sub a,b  x:(r3)+,y1     ;       y1 = q
    mac -y1,x1,b            ;       hp
    tfr x1,b x:(r3)+,x1 b,y1 ;       bp; x1 = the strike
    add x1,b
    mac y1,y0,b             ;       the new bp
    move a,x1               ;       x1 = the new lp
    move b,y0
    mpy y0,y0,a
    move a,y1
    mpy y1,y0,a  x:(r3)+,y1
    move a,y0
    mac -y1,y0,b x1,y0      ;       bp - bp^3 / 3
    mpy y0,y0,a
    move b,x:(r3-$5)
    move a,y0
    mpy x1,y0,a
    tfr x1,b a,y0
    mac -y1,y0,b            ;       the lowpass, rounded the same
; --- In's top past the filter as the gate closes: out = lp + bleed (In - lp); then the VCA
    tfr x0,a  x:(r3)+,y1
    sub b,a
    move a,y0
    mac y1,y0,b  x:(r3)+,y1
    move b,x1
    mpy y1,x1,b             ;       Out; r3 is past the data
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
