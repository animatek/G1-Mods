; Swarm (G1-Mods, frame8's variant 17): seven sawtooths spread around one pitch, after Braids' SAW
; SWARM (Mutable Instruments, MIT).
;   inputs 0 Master, 1 Detune CV, 2 HP CV        output 0 Out
;   parameters 0 Pitch, 1 Fine, 2 Detune, 3 HP, 4 Drive, 5 Level, 6 Clean
; Audio rate. A slave oscillator: Master brings the master's increment (a MasterOsc's; E4's,
; 329.6 Hz, when nothing is plugged in), Pitch and Fine are a ratio to it (their routines send
; 2^((v - 64) / 12) as 8.16 and 2^((v - 64) / 1200) / 2, so the code only multiplies).
; Saw i runs at inc + (i - 3) delta, delta = inc * 0.047 * d^2 (d = Detune + 4 * its CV, 0..1: up
; to 0.8 of a semitone a step). Their sum / 8 goes through an overdrive, x = s (1 + 15 Drive)
; held to -1..1, out = 2 x (0.75 - x^2 / 4), and a state variable highpass whose cutoff follows
; the pitch: f = (inc * 64) (0.0245 + 2 h^2), h = HP + 4 * its CV, from a quarter of the note to
; ten times it. Then Level, at an oscillator's level (a quarter of the word).
; Clean (not 0): the seven saws are summed as squares, and the sum's difference from the sample
; before, divided by 2 inc, is the sum of seven band-limited saws (a differentiated parabolic
; wave, all seven wraps at once; the detune makes their levels differ by up to 14 %).
; A module costs what its dearest sample costs. The seven phases are two words: saw i's phase is
; P + (i - 3) Q + c_i, P the sum of the increments, Q the sum of the deltas (each the whole
; word, wrapping by itself) and c_i where the saw began, so a saw is three instructions (Q
; more, its step from the saw before, into the sum) and nothing is written. Three turns, one a
; sample (each 32,000 times a second): 0 the increment and delta; 1 the highpass's f; 2 two
; increments as a shift that makes them 1/2 .. 1 and a quarter over that (Clean multiplies by
; it where it divided), and the increment taken with them. Drive's routine sends (1 + 15 Drive)
; / 16 and Level's a quarter of Level.
; X data (35 words):
; [0] this sample's turn, as its distance from the jump, [1] the increment to come,
; [2] the words of this data, [3] turn 0: the next turn's distance,, [4] Pitch's ratio (8.16),,
; [5] Fine's, halved,, [6] Detune,, [7] 0.047, [8] turn 1: the next turn's distance,, [9] HP,,
; [10] 0.0245, [11] turn 2: the next turn's distance,, [12] 1/4,
; [13] the sample's stream: the increment,, [14] P, the sum of the increments,, [15] delta,,
; [16] Q, the sum of the deltas,, [17] where the first saw began,,
; [18] the second from the first,, [19] Clean,, [20] the third from the second,, [21] and so on,,
; [22] , [23] , [24] , [25] the shift that makes two increments 1/2 .. 1,,
; [26] the last sum of squares, 48 bits,, [27] , [28] a quarter over two increments so shifted,,
; [29] Drive as (1 + 15 Drive) / 16,, [30] 0.75,, [31] the highpass's f,, [32] the bandpass,,
; [33] the lowpass,, [34] Level, a quarter.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 162 -> 143 cycles on the chip's dearest way (135 ->
; 127 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,x0            ; @in0  x0 = the master's increment
    move x:(r3),r1     ;       the turn's word, the way to its code: straight into r1
jumpt:
    bra r1                  ;       @to t0 t1 t2
; === turn 0: the increment; delta = inc * 0.047 * d^2, d = Detune + 4 CV in 0..1
t0:
    lua (r3+$3),r2
    move x:$0,y1            ; @in1  y1 = Detune CV
    move x:(r2)+,x1
    move x1,x:(r3)
    move x:(r2)+,y0
    mpy y0,x0,a x:(r2)+,y0
    asl #$6,a,a
    tfr y1,b x:(r2)+,x1
    move a,x0
    mpy y0,x0,a
    asl a
    asl #$2,b,b
    tst b a,x0              ;       inc
    clr b iflt              ;       below 0: 0
    add x1,b
    move x0,x:(r3+$1)
    move b,y0               ;       d, held to 1 by the move
    mpy y0,y0,a x:(r2)+,y1
    move a,y0               ;       d^2
    mpy y1,y0,a
    move a,y1
    mpy x0,y1,a
    move a,x:(r3+$f)
    bra join
; === turn 1: the highpass's f = (inc * 64) (0.0245 + 2 h^2), h = HP + 4 CV in 0..1; both held to 1
t1:
    lua (r3+$8),r2
    move x:$0,y0            ; @in2  y0 = HP CV
    move x:(r2)+,x1
    move x1,x:(r3)
    tfr y0,b x:(r2)+,x1
    asl #$2,b,b
    tst b
    clr b iflt              ;       below 0: 0
    add x1,b
    move b,y0
    mpy y0,y0,a x:(r2)+,x1 ;       h^2
    asl a
    add x1,a
    move a,y1               ;       held to 1 by the move
    move x:(r3+$1),a
    asl #$6,a,a
    move a,x1               ;       inc * 64, held to 1
    mpy y1,x1,a
    move a,x:(r3+$1f)
    bra join
; === turn 2: two increments as a shift (made 1/2 .. 1) and a quarter over that; the increment is taken with them
t2:
    lua (r3+$b),r2
    move x:(r3+$1),y0
    tfr y0,a
    asl a x:(r2)+,x1        ;       2 inc
    clb a,b
    normf b1,a              ;       1/2 .. 1
    move x1,x:(r3)
    move a,x0
    move x:(r2)+,a
    andi #$fe,ccr
    rep #<$c                ;       rep #12
    div x0,a                ;       12 bits in a0 (the first is the sign's)
    move b1,x:(r3+$19)
    move a0,a
    lsl #$c,a               ;       a1 = the quotient, 1/4 .. 1/2
    move y0,x:(r3+$d)
    move a1,x:(r3+$1c)
; === the sample: P and Q go on; the first saw is P - 3 Q + c_1
join:
    lua (r3+$d),r2
    move x:(r2)+,x1
    move x:(r2),a
    add x1,a
    move a1,x:(r2)+
    move x:(r2)+,x1
    move x:(r2),b
    add x1,b
    move b1,y1              ;       y1 = Q
    sub y1,a b1,x:(r2)+
    sub y1,a
    sub y1,a x:(r2)+,x1
    add x1,a x:(r2)+,x1       ;       saw 1 in a1 (what is over the word does not count)
    move x:(r2)+,b
    tst b
    bne clean
; --- as they are: the sum / 8 (b holds -7..7)
    add y1,a a1,x0          ;       x0 = saw 1 (the move takes a1 as it was); a = the next
    add x1,a x:(r2)+,x1
    tfr x0,b
    add y1,a a1,x0          ;       x0 = saw 2
    add x1,a x:(r2)+,x1
    add x0,b
    add y1,a a1,x0          ;       x0 = saw 3
    add x1,a x:(r2)+,x1
    add x0,b
    add y1,a a1,x0          ;       x0 = saw 4
    add x1,a x:(r2)+,x1
    add x0,b
    add y1,a a1,x0          ;       x0 = saw 5
    add x1,a x:(r2)+,x1
    add x0,b
    add y1,a a1,x0          ;       x0 = saw 6
    add x1,a x:(r2)+,x1
    add x0,b
    move a1,x0              ;       saw 7
    add x0,b
    asr #$3,b,b
    lua (r2+$3),r2          ;       past Clean's three words
    bra drive
; --- band-limited: S = the sum of squares / 8; (S - the last S) / (2 inc)
clean:
    add y1,a a1,x0          ;       x0 = saw 1 (the move takes a1 as it was); a = the next
    add x1,a x:(r2)+,x1
    mpy x0,x0,b
    add y1,a a1,x0          ;       x0 = saw 2
    add x1,a x:(r2)+,x1
    mac x0,x0,b
    add y1,a a1,x0          ;       x0 = saw 3
    add x1,a x:(r2)+,x1
    mac x0,x0,b
    add y1,a a1,x0          ;       x0 = saw 4
    add x1,a x:(r2)+,x1
    mac x0,x0,b
    add y1,a a1,x0          ;       x0 = saw 5
    add x1,a x:(r2)+,x1
    mac x0,x0,b
    add y1,a a1,x0          ;       x0 = saw 6
    add x1,a x:(r2)+,x1
    mac x0,x0,b
    move a1,x0              ;       saw 7
    mac x0,x0,b
    asr #$3,b,b             ;       S, under 0.875, in b1:b0
    move x:(r2),a
    move b1,x:(r2)+
    move x:(r2),a0          ;       the last S
    sub a,b b0,x:(r2)+      ;       D, under 2 inc either way
    normf x1,b              ;       by the shift,
    move x:(r2)+,x1
    move b,x0
    mpy x1,x0,b             ;       times a quarter over two increments so shifted,
    asl #$2,b,b             ;       is D / (2 inc)
; === the overdrive: x = s (1 + 15 Drive), out = 2 x (0.75 - x^2 / 4)
drive:
    move x:(r2)+,y1
    move b,x0               ;       s
    mpy x0,y1,a x:(r2)+,b
    asl #$4,a,a
    move a,x0               ;       x, held to -1..1
    mpy x0,x0,a
    asr #$2,a,a
    sub a,b
    move b,y1
    mpy x0,y1,a x:(r2)+,y1
    asl a
    move x:(r2)+,y0
; === the highpass: notch = in - 2 bp; lp += f bp; hp = notch - lp; bp += f hp
    move a,x0               ;       x0 = the overdrive's output
    move x:(r2),a
    mac y1,y0,a             ;       lp
    tfr x0,b                ;       held
    sub y0,b a,x1
    sub y0,b a,x:(r2)+      ;       notch
    sub x1,b                ;       hp
    tfr y0,a b,x0
    mac x0,y1,a x:(r2)+,y1 ;      bp
    move a,x:(r3+$20)
    mpy x0,y1,b r3,a        ;       Out: an oscillator's level, a quarter of the word
    move x:(r3+$2),x0
    add x0,a
    move a1,r3
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
