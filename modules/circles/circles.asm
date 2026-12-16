; Circles (G1-Mods, frame8's variant 23): a modal resonator of 16 partials, in the manner of Mutable
; Instruments' Rings (not its code: the partials' laws here are our own).
;   inputs 0 Master, 1 Struct CV, 2 Bright CV, 3 Damp CV, 4 In        output 0 Out
;   parameters 0 Pitch, 1 Structure, 2 Brightness, 3 Damping, 4 Position, 5 Level
; Audio rate. In is the exciter (noise through an envelope, a click, anything); the pitch comes
; from Master (a MasterOsc's; E4's, 329.6 Hz, when nothing is plugged in) times Pitch's ratio
; (its routine sends 2^((v - 64) / 12) as 8.16).
; Each partial n is a two-pole resonator, y = 2 r cos(w) y1 - r^2 y2 + g x, at
; f_n = f0 n (1 + 3.84 s^2 (n/16)^2): Structure s takes it from a string (0) to a bell (at 1 the
; sixteenth partial is at 4.8 times its place). Damping d: r_n = 1 - eps (1 + 4 n/16), eps =
; (1 - d)^4 / 1000 + 4e-6, so the high partials die first. Brightness b: the gain falls with n
; as 1 - 2 (n/16) (1 - b), down to none. Position p: the gain follows |sin(pi n (0.03 + p/2))|,
; the comb of where a string is struck. A partial past a quarter of the sample rate (24 kHz) is
; silent. The three CVs add to their knobs, 4 times, held to 0..1.
; The level: g carries the level's share (d^2 + 1/4) f0 / fs / 4. A two-pole's response to a
; strike is g / sin(w), so without f0 / fs the level fell 6 dB an octave more than the exciter's
; own (and the demo's struck C4 was 22 dB over full scale inside, clipped); with it the demo's
; struck C4 peaks where a stock oscillator does (-55.8 dBFS in G1-Emu, -53.7 at Level 127; OscA
; -54.1); from C4 to C6 it falls 9 dB where it fell 21 (the demo's noise is darker than white).
; A quieter exciter keeps less of its weakest partials: a partial whose g x is under the last
; bit of a sample does not build up.
; A module costs what its dearest sample costs. One partial's three coefficients are worked out
; in four stages, one a sample (all 16 in 64 samples, 1.5 kHz each): 0 f0 / fs, the three knobs
; with their CVs, the level's share and eps; 1 the partial's r, the brightness's weight and the
; stretch; 2 the position's weight, the partial's frequency and its cosine; 3 the three words,
; and the next partial.
; The resonators run every sample, seven instructions each. The coefficient is kept as
; 2 r cos(w) - 1, so y = y1 + (2 r cos(w) - 1) y1 - r^2 y2 + g x with nothing doubled; the sum
; takes each partial's last output as it is read, so Out is a sample late; and the new output
; is written where the one of two samples ago was. So a partial's two outputs change places
; every sample: an even stage's sample walks the partials up (the first of a partial's five
; words is y1, the last y2), an odd stage's walks them down (the last is y1, the first y2).
; X data (44 words; the last is the first of the partials' 80):
; [0] this sample's stage, as its distance from the jump, [1] the partial's n/16,
; [2] where its three coefficients are, [3] the words of all this data, with the partials',
; [4] Level, [5] stage 1: the next stage's distance,, [6] 1,, [7] r_n,, [8] the gain so far,,
; [9] 0.96: the stretch is 3.84 s^2 u^2,, [10] 1/8,,
; [11] an eighth of the stretch, 1 + 3.84 s^2 u^2,, [12] the last word of the partials,
; [13] stage 3: the next stage's distance,, [14] 1/8,,
; [15] 1/16: from one partial's n/16 to the next's, and the first's,,
; [16] the last word of the partials,, [17] the first partial's coefficients,
; [18] stage 0: the next stage's distance,, [19] Pitch's ratio (8.16),, [20] 1,, [21] f0 / fs,,
; [22] Structure,, [23] Structure with its CV,, [24] Brightness,, [25] Brightness with its CV,,
; [26] Damping,, [27] 1/4,, [28] the level's share, (d^2 + 1/4) f0 / fs / 4,,
; [29] 1e-3: eps = d^4 / 1000 + 4e-6,, [30] 4e-6,, [31] eps,
; [32] stage 2: the next stage's distance,, [33] Position,,
; [34] 0.06: Position's offset, 0.03, times u,, [35] 1,,
; [36] 1/2: a partial past it (a quarter of the sample rate, 24 kHz) is silent,,
; [37] cos(pi v) / 4 = c0 + z (c1 + z (c2 + z (c3 + z c4))), z = (2 v)^2: c4,, [38] c3,,
; [39] c2,, [40] c1,, [41] c0, 1/4,, [42] the partial's cos(w) / 4,
; [43] the first partial's first word: the sixteen partials start here, five words each (an output, 2 r cos(w) - 1, g, r^2, the other output).
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it. r1 goes to the partial being worked out, r2 walks the partials.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 231 -> 213 cycles on the chip's dearest way (191 ->
; 184 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,x0            ; @in0  x0 = the master's increment, four times
    move x:(r3),r1     ;       the turn's word, the way to its code: straight into r1
jumpt:
    bra r1                  ;       @to s0 s1 s2 s3
; === stage 1: r_n = 1 - eps (1 + 4u); the brightness's weight 1 - 2u (1 - b) onto the level's share; an eighth of
;     the stretch, 1 + 3.84 s^2 u^2
s1:
    lua (r3+$5),r2
    move x:(r3+$1),x0
    move x:(r3+$1f),b
    move x:(r2)+,x1
    move x1,x:(r3) b,y1
    mpy x0,y1,a x:(r2)+,x1
    asl #$2,a,a             ;       4 u eps
    add a,b
    tfr x1,a
    sub b,a
    move x:(r3+$19),y1
    tfr x1,a a,x:(r2)+
    sub y1,a
    tfr x1,b
    move a,y1               ;       1 - b
    mpy x0,y1,a
    asl a
    sub a,b
    tst b
    clr b iflt
    move x:(r3+$1c),y0
    move b,y1               ;       the brightness's weight
    mpy y1,y0,a
    move x:(r3+$17),y0
    mpy y0,y0,a a,x:(r2)+
    move x:(r2)+,y1
    mpy x0,x0,a a,y0        ;       s^2
    move a,x1               ;       u^2
    mpy x1,y0,a
    move a,x1
    mpy y1,x1,a x:(r2)+,x1
    asr a
    add x1,a
    move a,x:(r2)+            ;       (1 + 3.84 s^2 u^2) / 8
    move x:(r2)+,x1
    bra down
; === stage 3: 2 r cos(w) - 1, g and r^2 into the partial's words; the next partial
s3:
    lua (r3+$d),r2
    move x:(r3+$7),y1
    move r3,b
    move x:(r2)+,x1
    move x1,x:(r3)
    move x:(r3+$2a),x1
    mpy y1,x1,a x:(r2)+,x0
    sub x0,a
    move x:(r3+$2),x0
    add x0,b
    asl #$3,a,a             ;       8 (r cos / 4 - 1/8)
    move b1,r1
    move y1,x1
    mpy y1,x1,a a,x:(r1)+   ;       2 r cos(w) - 1
    move x:(r3+$8),b
    move b,x:(r1)+          ;       g
    move a,x:(r1)+          ;       r^2
    move x:(r3+$1),a
    move x:(r2)+,y0
    add y0,a x0,b           ;       the next partial's n/16 (the sixteenth's is 1: the move holds it)
    add #<$5,b
    move x:(r2)+,x1
    cmp x1,b x:(r2)+,x0
    tfr y0,a ifgt           ;       after the sixteenth, the first
    tfr x0,b ifgt
    move a,x:(r3+$1)
    move b1,x:(r3+$2)
; === the resonators on an odd stage's sample, from the last partial down
down:
    move r3,a
    add x1,a
    move x:$0,y0            ; @in4  y0 = In, the exciter
    move a1,r2              ;       the last partial's last word
    clr b
    move x:(r2)-,x0         ;       partial 16: y1
    tfr x0,a x:(r2)-,y1     ;       y1 ; y1 = r^2
    add x0,b x:(r2)-,x1     ;       the sum takes y1 ; x1 = g
    mac x1,y0,a x:(r2)-,x1  ;       g x ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2),x0   ;       + 2 r cos(w) y1 ; x0 = y2
    mac -x0,y1,a            ;       - r^2 y2
    move a,x:(r2)-          ;       the new output where y2 was
    move x:(r2)-,x0         ;       partial 15: y1
    tfr x0,a x:(r2)-,y1     ;       y1 ; y1 = r^2
    add x0,b x:(r2)-,x1     ;       the sum takes y1 ; x1 = g
    mac x1,y0,a x:(r2)-,x1  ;       g x ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2),x0   ;       + 2 r cos(w) y1 ; x0 = y2
    mac -x0,y1,a            ;       - r^2 y2
    move a,x:(r2)-          ;       the new output where y2 was
    move x:(r2)-,x0         ;       partial 14: y1
    tfr x0,a x:(r2)-,y1     ;       y1 ; y1 = r^2
    add x0,b x:(r2)-,x1     ;       the sum takes y1 ; x1 = g
    mac x1,y0,a x:(r2)-,x1  ;       g x ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2),x0   ;       + 2 r cos(w) y1 ; x0 = y2
    mac -x0,y1,a            ;       - r^2 y2
    move a,x:(r2)-          ;       the new output where y2 was
    move x:(r2)-,x0         ;       partial 13: y1
    tfr x0,a x:(r2)-,y1     ;       y1 ; y1 = r^2
    add x0,b x:(r2)-,x1     ;       the sum takes y1 ; x1 = g
    mac x1,y0,a x:(r2)-,x1  ;       g x ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2),x0   ;       + 2 r cos(w) y1 ; x0 = y2
    mac -x0,y1,a            ;       - r^2 y2
    move a,x:(r2)-          ;       the new output where y2 was
    move x:(r2)-,x0         ;       partial 12: y1
    tfr x0,a x:(r2)-,y1     ;       y1 ; y1 = r^2
    add x0,b x:(r2)-,x1     ;       the sum takes y1 ; x1 = g
    mac x1,y0,a x:(r2)-,x1  ;       g x ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2),x0   ;       + 2 r cos(w) y1 ; x0 = y2
    mac -x0,y1,a            ;       - r^2 y2
    move a,x:(r2)-          ;       the new output where y2 was
    move x:(r2)-,x0         ;       partial 11: y1
    tfr x0,a x:(r2)-,y1     ;       y1 ; y1 = r^2
    add x0,b x:(r2)-,x1     ;       the sum takes y1 ; x1 = g
    mac x1,y0,a x:(r2)-,x1  ;       g x ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2),x0   ;       + 2 r cos(w) y1 ; x0 = y2
    mac -x0,y1,a            ;       - r^2 y2
    move a,x:(r2)-          ;       the new output where y2 was
    move x:(r2)-,x0         ;       partial 10: y1
    tfr x0,a x:(r2)-,y1     ;       y1 ; y1 = r^2
    add x0,b x:(r2)-,x1     ;       the sum takes y1 ; x1 = g
    mac x1,y0,a x:(r2)-,x1  ;       g x ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2),x0   ;       + 2 r cos(w) y1 ; x0 = y2
    mac -x0,y1,a            ;       - r^2 y2
    move a,x:(r2)-          ;       the new output where y2 was
    move x:(r2)-,x0         ;       partial 9: y1
    tfr x0,a x:(r2)-,y1     ;       y1 ; y1 = r^2
    add x0,b x:(r2)-,x1     ;       the sum takes y1 ; x1 = g
    mac x1,y0,a x:(r2)-,x1  ;       g x ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2),x0   ;       + 2 r cos(w) y1 ; x0 = y2
    mac -x0,y1,a            ;       - r^2 y2
    move a,x:(r2)-          ;       the new output where y2 was
    move x:(r2)-,x0         ;       partial 8: y1
    tfr x0,a x:(r2)-,y1     ;       y1 ; y1 = r^2
    add x0,b x:(r2)-,x1     ;       the sum takes y1 ; x1 = g
    mac x1,y0,a x:(r2)-,x1  ;       g x ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2),x0   ;       + 2 r cos(w) y1 ; x0 = y2
    mac -x0,y1,a            ;       - r^2 y2
    move a,x:(r2)-          ;       the new output where y2 was
    move x:(r2)-,x0         ;       partial 7: y1
    tfr x0,a x:(r2)-,y1     ;       y1 ; y1 = r^2
    add x0,b x:(r2)-,x1     ;       the sum takes y1 ; x1 = g
    mac x1,y0,a x:(r2)-,x1  ;       g x ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2),x0   ;       + 2 r cos(w) y1 ; x0 = y2
    mac -x0,y1,a            ;       - r^2 y2
    move a,x:(r2)-          ;       the new output where y2 was
    move x:(r2)-,x0         ;       partial 6: y1
    tfr x0,a x:(r2)-,y1     ;       y1 ; y1 = r^2
    add x0,b x:(r2)-,x1     ;       the sum takes y1 ; x1 = g
    mac x1,y0,a x:(r2)-,x1  ;       g x ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2),x0   ;       + 2 r cos(w) y1 ; x0 = y2
    mac -x0,y1,a            ;       - r^2 y2
    move a,x:(r2)-          ;       the new output where y2 was
    move x:(r2)-,x0         ;       partial 5: y1
    tfr x0,a x:(r2)-,y1     ;       y1 ; y1 = r^2
    add x0,b x:(r2)-,x1     ;       the sum takes y1 ; x1 = g
    mac x1,y0,a x:(r2)-,x1  ;       g x ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2),x0   ;       + 2 r cos(w) y1 ; x0 = y2
    mac -x0,y1,a            ;       - r^2 y2
    move a,x:(r2)-          ;       the new output where y2 was
    move x:(r2)-,x0         ;       partial 4: y1
    tfr x0,a x:(r2)-,y1     ;       y1 ; y1 = r^2
    add x0,b x:(r2)-,x1     ;       the sum takes y1 ; x1 = g
    mac x1,y0,a x:(r2)-,x1  ;       g x ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2),x0   ;       + 2 r cos(w) y1 ; x0 = y2
    mac -x0,y1,a            ;       - r^2 y2
    move a,x:(r2)-          ;       the new output where y2 was
    move x:(r2)-,x0         ;       partial 3: y1
    tfr x0,a x:(r2)-,y1     ;       y1 ; y1 = r^2
    add x0,b x:(r2)-,x1     ;       the sum takes y1 ; x1 = g
    mac x1,y0,a x:(r2)-,x1  ;       g x ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2),x0   ;       + 2 r cos(w) y1 ; x0 = y2
    mac -x0,y1,a            ;       - r^2 y2
    move a,x:(r2)-          ;       the new output where y2 was
    move x:(r2)-,x0         ;       partial 2: y1
    tfr x0,a x:(r2)-,y1     ;       y1 ; y1 = r^2
    add x0,b x:(r2)-,x1     ;       the sum takes y1 ; x1 = g
    mac x1,y0,a x:(r2)-,x1  ;       g x ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2),x0   ;       + 2 r cos(w) y1 ; x0 = y2
    mac -x0,y1,a            ;       - r^2 y2
    move a,x:(r2)-          ;       the new output where y2 was
    move x:(r2)-,x0         ;       partial 1: y1
    tfr x0,a x:(r2)-,y1     ;       y1 ; y1 = r^2
    add x0,b x:(r2)-,x1     ;       the sum takes y1 ; x1 = g
    mac x1,y0,a x:(r2)-,x1  ;       g x ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2),x0   ;       + 2 r cos(w) y1 ; x0 = y2
    mac -x0,y1,a b,x1       ;       - r^2 y2
    move a,x:(r2)-          ;       the new output where y2 was
    move x:(r3+$4),y1
    mpy y1,x1,a
    tfr a,b
    bra out
; === stage 0: f0 / fs from the master and Pitch's ratio; Structure, Brightness and Damping with their CVs; the
;     level's share (d^2 + 1/4) f0 / fs / 4 and eps = d^4 1e-3 + 4e-6, d = 1 - damping
s0:
    lua (r3+$12),r2
    move x:$0,y1            ; @in1  y1 = Struct CV
    move x:(r2)+,x1
    move x1,x:(r3)
    move x:(r2)+,y0
    mpy y0,x0,a x:(r2)+,x1
    asl #$6,a,a
    move a,x:(r2)+ a,y0     ;       f0 / fs, for the level's share
    tfr y1,a x:(r2)+,x0
    asl #$2,a,a
    add x0,a
    tst a
    clr a iflt              ;       not under 0; over 1 the move holds it
    move x:$0,y1            ; @in2  y1 = Bright CV
    move a,x:(r2)+
    tfr y1,a x:(r2)+,x0
    asl #$2,a,a
    add x0,a
    tst a
    clr a iflt              ;       not under 0; over 1 the move holds it
    move x:$0,y1            ; @in3  y1 = Damp CV
    move a,x:(r2)+
    tfr y1,a x:(r2)+,x0
    asl #$2,a,a
    add x0,a
    tst a
    clr a iflt              ;       not under 0; over 1 the move holds it
    tfr x1,a a,x0
    sub x0,a
    move a,x0               ;       d
    mpy x0,x0,a x:(r2)+,b
    move a,x0               ;       d^2
    add x0,b
    asr #$2,b,b
    mpy x0,x0,a b,x1
    mpy x1,y0,b             ;       the level's share, (d^2 + 1/4) / 4 f0 / fs
    move a,x0               ;       d^4
    move b,x:(r2)+
    move x:(r2)+,y1
    mpy x0,y1,a x:(r2)+,b
    add a,b
    move b,x:(r2)+
    bra up
; === stage 2: the position's |sin(pi pos n)| onto the gain, pos = 0.03 + knob/2 (the sine as 4p (1 - |p|) on p =
;     (pos n) mod 2, the word's own wrap); q = 2 f_n / fs = 32 (f0/fs) u times the stretch, no gain when it is past
;     1/2; cos(pi q) / 4 by the polynomial in z = q^2
s2:
    lua (r3+$20),r2
    move x:(r3+$1),x0
    move x:(r2)+,x1
    move x1,x:(r3)
    move x:(r2)+,y0
    mpy y0,x0,a x:(r2)+,y0
    asl #$3,a,a
    mac y0,x0,a             ;       + 0.06 u = 0.03 n / 8
    move x:(r3+$8),y1
    move a1,y0              ;       mod 2
    tfr y0,a x:(r2)+,x1
    abs a
    tfr x1,b
    sub a,b
    move b,x1
    mpy x1,y0,a
    asl #$2,a,a
    abs a
    move x:(r3+$15),y0
    mpy y0,x0,b a,x1
    asl #$5,b,b             ;       32 (f0/fs) u
    mpy y1,x1,a
    move b,x0
    move x:(r3+$b),y0
    mpy y0,x0,a x:(r2)+,x1 a,y1 ;       g
    asl #$3,a,a
    clr b
    cmp x1,a
    tfr x1,a ifge
    tfr y1,b iflt
    move a,x0               ;       q
    mpy x0,x0,a x:(r2)+,y1
    move b,x:(r3+$8)
    move a,x1               ;       z
    move x:(r2)+,a
    mac y1,x1,a
    move x:(r2)+,a a,y1
    mac y1,x1,a
    move x:(r2)+,a a,y1
    mac y1,x1,a
    move x:(r2)+,a a,y1
    mac y1,x1,a
    move a,x:(r2)+             ;       cos / 4
; === the resonators on an even stage's sample, from the first partial up
up:
    lua (r3+$2b),r2
    clr b
    move x:$0,y0            ; @in4  y0 = In, the exciter
    move x:(r2)+,x0         ;       partial 1: y1
    tfr x0,a x:(r2)+,x1     ;       y1 ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2)+,x1  ;       2 r cos(w) y1 ; x1 = g
    mac x1,y0,a x:(r2)+,x1  ;       + g x ; x1 = r^2
    add x0,b x:(r2),x0      ;       the sum takes y1 ; x0 = y2
    mac -x1,x0,a            ;       - r^2 y2
    move a,x:(r2)+          ;       the new output where y2 was
    move x:(r2)+,x0         ;       partial 2: y1
    tfr x0,a x:(r2)+,x1     ;       y1 ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2)+,x1  ;       2 r cos(w) y1 ; x1 = g
    mac x1,y0,a x:(r2)+,x1  ;       + g x ; x1 = r^2
    add x0,b x:(r2),x0      ;       the sum takes y1 ; x0 = y2
    mac -x1,x0,a            ;       - r^2 y2
    move a,x:(r2)+          ;       the new output where y2 was
    move x:(r2)+,x0         ;       partial 3: y1
    tfr x0,a x:(r2)+,x1     ;       y1 ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2)+,x1  ;       2 r cos(w) y1 ; x1 = g
    mac x1,y0,a x:(r2)+,x1  ;       + g x ; x1 = r^2
    add x0,b x:(r2),x0      ;       the sum takes y1 ; x0 = y2
    mac -x1,x0,a            ;       - r^2 y2
    move a,x:(r2)+          ;       the new output where y2 was
    move x:(r2)+,x0         ;       partial 4: y1
    tfr x0,a x:(r2)+,x1     ;       y1 ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2)+,x1  ;       2 r cos(w) y1 ; x1 = g
    mac x1,y0,a x:(r2)+,x1  ;       + g x ; x1 = r^2
    add x0,b x:(r2),x0      ;       the sum takes y1 ; x0 = y2
    mac -x1,x0,a            ;       - r^2 y2
    move a,x:(r2)+          ;       the new output where y2 was
    move x:(r2)+,x0         ;       partial 5: y1
    tfr x0,a x:(r2)+,x1     ;       y1 ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2)+,x1  ;       2 r cos(w) y1 ; x1 = g
    mac x1,y0,a x:(r2)+,x1  ;       + g x ; x1 = r^2
    add x0,b x:(r2),x0      ;       the sum takes y1 ; x0 = y2
    mac -x1,x0,a            ;       - r^2 y2
    move a,x:(r2)+          ;       the new output where y2 was
    move x:(r2)+,x0         ;       partial 6: y1
    tfr x0,a x:(r2)+,x1     ;       y1 ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2)+,x1  ;       2 r cos(w) y1 ; x1 = g
    mac x1,y0,a x:(r2)+,x1  ;       + g x ; x1 = r^2
    add x0,b x:(r2),x0      ;       the sum takes y1 ; x0 = y2
    mac -x1,x0,a            ;       - r^2 y2
    move a,x:(r2)+          ;       the new output where y2 was
    move x:(r2)+,x0         ;       partial 7: y1
    tfr x0,a x:(r2)+,x1     ;       y1 ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2)+,x1  ;       2 r cos(w) y1 ; x1 = g
    mac x1,y0,a x:(r2)+,x1  ;       + g x ; x1 = r^2
    add x0,b x:(r2),x0      ;       the sum takes y1 ; x0 = y2
    mac -x1,x0,a            ;       - r^2 y2
    move a,x:(r2)+          ;       the new output where y2 was
    move x:(r2)+,x0         ;       partial 8: y1
    tfr x0,a x:(r2)+,x1     ;       y1 ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2)+,x1  ;       2 r cos(w) y1 ; x1 = g
    mac x1,y0,a x:(r2)+,x1  ;       + g x ; x1 = r^2
    add x0,b x:(r2),x0      ;       the sum takes y1 ; x0 = y2
    mac -x1,x0,a            ;       - r^2 y2
    move a,x:(r2)+          ;       the new output where y2 was
    move x:(r2)+,x0         ;       partial 9: y1
    tfr x0,a x:(r2)+,x1     ;       y1 ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2)+,x1  ;       2 r cos(w) y1 ; x1 = g
    mac x1,y0,a x:(r2)+,x1  ;       + g x ; x1 = r^2
    add x0,b x:(r2),x0      ;       the sum takes y1 ; x0 = y2
    mac -x1,x0,a            ;       - r^2 y2
    move a,x:(r2)+          ;       the new output where y2 was
    move x:(r2)+,x0         ;       partial 10: y1
    tfr x0,a x:(r2)+,x1     ;       y1 ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2)+,x1  ;       2 r cos(w) y1 ; x1 = g
    mac x1,y0,a x:(r2)+,x1  ;       + g x ; x1 = r^2
    add x0,b x:(r2),x0      ;       the sum takes y1 ; x0 = y2
    mac -x1,x0,a            ;       - r^2 y2
    move a,x:(r2)+          ;       the new output where y2 was
    move x:(r2)+,x0         ;       partial 11: y1
    tfr x0,a x:(r2)+,x1     ;       y1 ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2)+,x1  ;       2 r cos(w) y1 ; x1 = g
    mac x1,y0,a x:(r2)+,x1  ;       + g x ; x1 = r^2
    add x0,b x:(r2),x0      ;       the sum takes y1 ; x0 = y2
    mac -x1,x0,a            ;       - r^2 y2
    move a,x:(r2)+          ;       the new output where y2 was
    move x:(r2)+,x0         ;       partial 12: y1
    tfr x0,a x:(r2)+,x1     ;       y1 ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2)+,x1  ;       2 r cos(w) y1 ; x1 = g
    mac x1,y0,a x:(r2)+,x1  ;       + g x ; x1 = r^2
    add x0,b x:(r2),x0      ;       the sum takes y1 ; x0 = y2
    mac -x1,x0,a            ;       - r^2 y2
    move a,x:(r2)+          ;       the new output where y2 was
    move x:(r2)+,x0         ;       partial 13: y1
    tfr x0,a x:(r2)+,x1     ;       y1 ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2)+,x1  ;       2 r cos(w) y1 ; x1 = g
    mac x1,y0,a x:(r2)+,x1  ;       + g x ; x1 = r^2
    add x0,b x:(r2),x0      ;       the sum takes y1 ; x0 = y2
    mac -x1,x0,a            ;       - r^2 y2
    move a,x:(r2)+          ;       the new output where y2 was
    move x:(r2)+,x0         ;       partial 14: y1
    tfr x0,a x:(r2)+,x1     ;       y1 ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2)+,x1  ;       2 r cos(w) y1 ; x1 = g
    mac x1,y0,a x:(r2)+,x1  ;       + g x ; x1 = r^2
    add x0,b x:(r2),x0      ;       the sum takes y1 ; x0 = y2
    mac -x1,x0,a            ;       - r^2 y2
    move a,x:(r2)+          ;       the new output where y2 was
    move x:(r2)+,x0         ;       partial 15: y1
    tfr x0,a x:(r2)+,x1     ;       y1 ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2)+,x1  ;       2 r cos(w) y1 ; x1 = g
    mac x1,y0,a x:(r2)+,x1  ;       + g x ; x1 = r^2
    add x0,b x:(r2),x0      ;       the sum takes y1 ; x0 = y2
    mac -x1,x0,a            ;       - r^2 y2
    move a,x:(r2)+          ;       the new output where y2 was
    move x:(r2)+,x0         ;       partial 16: y1
    tfr x0,a x:(r2)+,x1     ;       y1 ; x1 = 2 r cos(w) - 1
    mac x1,x0,a x:(r2)+,x1  ;       2 r cos(w) y1 ; x1 = g
    mac x1,y0,a x:(r2)+,x1  ;       + g x ; x1 = r^2
    add x0,b x:(r2),x0      ;       the sum takes y1 ; x0 = y2
    mac -x1,x0,a            ;       - r^2 y2
    move b,x1
    move x:(r3+$4),y1
    mpy y1,x1,a a,x:(r2)+   ;       the new output where y2 was
    tfr a,b
out:
    move r3,a
    move x:(r3+$3),x0
    add x0,a
    move a1,r3
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
