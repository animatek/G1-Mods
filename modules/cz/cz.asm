; CZ (G1-Mods, frame8's variant 20): Casio's phase distortion, after the uPD933 as read in MAME
; (Devin Acker, BSD-3).
;   inputs 0 Master, 1 DCW CV        output 0 Out
;   parameters 0 Pitch, 1 Fine, 2 Wave A (0-6), 3 Wave B (0-7), 4 Window (0-5), 5 DCW, 6 Level
; Audio rate. A slave oscillator: Master brings the master's increment (a MasterOsc's; E4's,
; 329.6 Hz, when nothing is plugged in), Pitch and Fine are a ratio to it (their routines send
; 2^((v - 64) / 12) as 8.16 and 2^((v - 64) / 1200) / 2, so the code only multiplies).
; A cosine read through a bent phase: the DCW (the depth, plus 4 * its CV) moves the pivot of a
; phase map of straight pieces, so every wave is a sine at DCW 0 and its namesake at the top.
; Wave A and B take turns, a period each (the CZ's "1 + 2"); Wave B 0 is "as A", 1-7 the waves.
; Waves 0-6: Saw (a fast rise to the pivot, a slow fall), Square (rise, hold, the same upside
; down), Pulse (a whole cycle squeezed into twice the pivot, then held), DblSine (a cycle in
; each part), SawPulse (half a cycle, a squeezed half, held), Reso (the frequency times 1 + 16
; DCW, synced to the period: the resonance sweep), DblPulse (the pulse at twice the frequency).
; Windows 0-5: none, Saw (fades over the period), Tri (peaks in the middle), Trap (holds, fades
; over the second half), Pulse (fades over the first half, silent after), DblSaw (two fades).
; The chip limits the DCW at high pitches (the pivot at least 4.8 times the increment): kept,
; it keeps narrow pulses audible and tames the aliasing. Nothing else does: the CZ had nothing.
; Units: u = the phase / 2 (0..$7FFFFF a period), H = $400000 (half), d = DCW / 2, the pivot
; p = H - d. The phase map's g (0..$7FFFFF) goes to -cos(2 pi g) by a parabolic sine.
; A module costs what its dearest sample costs, so what does not change with the sample is
; worked out in four turns, one a sample (each 24,000 times a second, the G1's control rate):
; 0 the increment, the DCW with its CV, the other period's wave; 1 the chip's limit, d, the
; pivot and 1 - the pivot; 2 a quarter over 1 - the pivot; 3 the pivot as a shift and a quarter
; over it so shifted, and the pivot taken with them. The maps divide by p and by 1 - p: the
; sample's path multiplies by those. A wave's code and a window's are reached by one jump each;
; the distances are what Wave A's, Wave B's and Window's routines send. The phase counts two
; periods to the word: its top bit is which of the two waves, the rest u.
; X data (35 words):
; [0] this sample's turn, as its distance from the jump,
; [1] Wave B's code as its distance from the waves' jump (0: as A),
; [2] the DCW with its CV, halved, [3] the pivot to come, [4] 1 - the pivot, [5] d,
; [6] a quarter over 1 - p, [7] 1/2, [8] $3FFFFF, [9] 1, [10] Level, [11] the words of this data,
; [12] turn 0: the next turn's distance,, [13] Pitch's ratio (8.16),, [14] Fine's, halved,,
; [15] the DCW,, [16] $7F0000, [17] turn 1: the next turn's distance,, [18] 1/2,
; [19] turn 2: the next turn's distance,, [20] 1/4, [21] turn 3: the next turn's distance,,
; [22] 1/4, [23] the sample's stream: half the increment (two periods are the whole word),,
; [24] the phase, two periods to the word,,
; [25] Wave A's code as its distance from the waves' jump,, [26] the other period's,, [27] u,,
; [28] the pivot p,, [29] the shift that makes p 1/2 .. 1,, [30] a quarter over p so shifted,
; [31] the cosine's stream: 1/2,, [32] 1,, [33] 0.225,,
; [34] the window's code as its distance from the windows' jump.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 172 -> 157 cycles on the chip's dearest way (143 ->
; 137 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,x0            ; @in0  x0 = the master's increment
    move x:(r3),r1     ;       the turn's word, the way to its code: straight into r1
jumpt:
    bra r1                  ;       @to t0 t1 t2 t3
; === turn 0: half the increment; the DCW with its CV, 0 .. $7F0000, halved; the other period's wave
t0:
    lua (r3+$c),r2
    move x:$0,y1            ; @in1  y1 = DCW CV
    move x:(r2)+,x1
    move x:(r2)+,y0
    mpy y0,x0,a x:(r2)+,y0
    asl #$6,a,a
    move x1,x:(r3)
    move a,x0
    mpy y0,x0,a             ;       half the increment: Fine's ratio is halved
    move a,x:(r3+$17)
    tfr y1,a x:(r2)+,x1
    asl #$2,a,a
    add x1,a x:(r2)+,x1
    tst a
    clr a iflt
    cmp x1,a
    tfr x1,a ifgt
    asr a
    move x:(r3+$19),x1
    move a1,x:(r3+$2)
    move x:(r3+$1),a
    tst a
    tfr x1,a ifeq           ;       Wave B 0: as A
    move a1,x:(r3+$1a)
    bra join
; === turn 1: d = the DCW's half, at most H - 5 inc (the chip's pitch limit); the pivot H - d, and 1 - it, H + d
t1:
    lua (r3+$11),r2
    move x:(r3+$17),b
    move x:(r2)+,x1 b,y0
    move x1,x:(r3)
    move x:(r3+$2),x1
    asl #$2,b,b
    add y0,b x:(r2)+,y0     ;       5 times half the increment
    asl b                   ;       5 inc
    tfr y0,a
    sub b,a                 ;       the limit
    clr a iflt
    cmp x1,a
    tfr x1,a ifgt           ;       d = min(d, the limit)
    tfr a,b
    move a1,x:(r3+$5)
    neg a
    add y0,a
    add y0,b
    move a1,x:(r3+$3)            ;       p, >= $8000
    move b1,x:(r3+$4)            ;       1 - p, 1/2 .. 1
    bra join
; === turn 2: a quarter over 1 - p
t2:
    lua (r3+$13),r2
    move x:(r3+$4),x0
    move x:(r2)+,x1
    move x1,x:(r3)
    move x:(r2)+,a
    andi #$fe,ccr
    rep #<$c                ;       rep #12
    div x0,a                ;       12 bits in a0 (the first is the sign's)
    move a0,a
    lsl #$c,a               ;       a1 = the quotient, 1/4 .. 1/2
    move a1,x:(r3+$6)
    bra join
; === turn 3: p as a shift (made 1/2 .. 1) and a quarter over that; the pivot is taken with them
t3:
    lua (r3+$15),r2
    move x:(r3+$3),y0
    tfr y0,a
    move x:(r2)+,x1
    clb a,b
    normf b1,a              ;       1/2 .. 1
    move x1,x:(r3)
    move a,x0
    move x:(r2)+,a
    andi #$fe,ccr
    rep #<$c                ;       rep #12
    div x0,a                ;       12 bits in a0 (the first is the sign's)
    move b1,x:(r3+$1d)
    move a0,a
    lsl #$c,a               ;       a1 = the quotient, 1/4 .. 1/2
    move y0,x:(r3+$1c)
    move a1,x:(r3+$1e)
; === the sample: the phase, which of the two waves, u
join:
    lua (r3+$17),r2
    move x:(r2)+,x1
    move x:(r2),b
    add x1,b
    move b1,x:(r2)+
    move x:(r2)+,x1
    lsl b x:(r2)+,a         ;       the top bit: which period
    tfr x1,a ifcc           ;       A's
    lsr b                   ;       u
    move a1,r1
    move b1,x0
    move b1,x:(r2)+
    move x:(r2)+,y0            ;       x0 = u, y0 = p, b = u for the waves
jumpw:
    bra r1                  ;       @to saw squ pul dsn res dpl swp
; --- Saw: u < p: g = (u / p) H, else H + ((u - p) / (1 - p)) H
saw:
    move x0,a
    cmp y0,a
    bge saw2
    move x:(r2)+,x1
    normf x1,a              ;       by p's shift,
    move x:(r2)+,x1 a,y1
    mpy y1,x1,a             ;       times a quarter over p so shifted: a quarter of the quotient
    asl a
    bra cosn
saw2:
    sub y0,a                ;       u - p
    move x:(r3+$6),x1
    move a,y1
    mpy y1,x1,a
    asl a
    move x:(r3+$7),x1
    add x1,a
    bra cosn
; --- Square: v = u mod H; v < p: g = (v / p) H, else H - 1; plus H in the second half
squ:
    move x:(r3+$8),x1
    move x0,a
    and x1,a                ;       v
    sub a,b                 ;       the half's base
    cmp y0,a
    bge squ2
    move x:(r2)+,x1
    normf x1,a              ;       by p's shift,
    move x:(r2)+,x1 a,y1
    mpy y1,x1,a             ;       times a quarter over p so shifted: a quarter of the quotient
    asl a
    add b,a
    bra cosn
squ2:
    move x:(r3+$8),a
    add b,a
    bra cosn
; --- Pulse: u / 2 < p: g = (u / 2) / p (a whole cycle in 2 p), else hold
pul:
    move x0,a
    lsr a
    cmp y0,a
    bge hold
    move x:(r2)+,x1
    normf x1,a              ;       by p's shift,
    move x:(r2)+,x1 a,y1
    mpy y1,x1,a             ;       times a quarter over p so shifted: a quarter of the quotient
    asl #$2,a,a
    bra cosn
; --- DblSine: u < p: g = u / p, else (u - p) / (1 - p): a whole cycle in each part
dsn:
    move x0,a
    cmp y0,a
    bge dsn2
    move x:(r2)+,x1
    normf x1,a              ;       by p's shift,
    move x:(r2)+,x1 a,y1
    mpy y1,x1,a             ;       times a quarter over p so shifted: a quarter of the quotient
    asl #$2,a,a
    bra cosn
dsn2:
    sub y0,a
    move x:(r3+$6),x1
    move a,y1
    mpy y1,x1,a
    asl #$2,a,a
    bra cosn
; --- Reso: g = u + 32 u d mod 1 (frequency x (1 + 16 dcw), synced to the period)
res:
    move x:(r3+$5),y1
    mpy x0,y1,a             ;       u d
    lsl #$5,a
    add x0,a
    move x:(r3+$9),x1
    and x1,a
    bra cosn
; --- DblPulse: v = u mod H; v < p: g = (v / p) H, else hold
dpl:
    move x:(r3+$8),x1
    move x0,a
    and x1,a
    cmp y0,a
    bge hold
    move x:(r2)+,x1
    normf x1,a              ;       by p's shift,
    move x:(r2)+,x1 a,y1
    mpy y1,x1,a             ;       times a quarter over p so shifted: a quarter of the quotient
    asl a
    bra cosn
hold:
    move x:(r3+$9),a
    bra cosn
; --- SawPulse: u < H: g = u; u - H < p: H + ((u - H) / p) H; else hold
swp:
    move x0,a
    move x:(r3+$7),x1
    cmp x1,a
    blt cosn
    sub x1,a
    cmp y0,a
    bge hold
    tfr x1,b x:(r2)+,x1
    normf x1,a              ;       by p's shift,
    move x:(r2)+,x1 a,y1
    mpy y1,x1,a             ;       times a quarter over p so shifted: a quarter of the quotient
    asl a
    add b,a
; === cos(2 pi g) = sin(2 pi (g - 1/4)) by the parabolic sine (as TZFM)
cosn:
    lua (r3+$1f),r2
    lsl a                   ;       2 g: one cycle = the 24-bit word
    move x:(r2)+,x1
    sub x1,a                ;       - a quarter
    move a1,x0              ;       p in [-1, 1)
    tfr x0,a x:(r2)+,b
    abs a
    sub a,b                 ;       1 - |p|
    move b,y0
    mpy y0,x0,a x:(r2)+,y1  ;       p (1 - |p|), within +-0.25
    asl #$2,a,a             ;       s
    move x:(r2)+,b
    abs a a,x0
    move a,y0               ;       |s|
    mpy y0,x0,a             ;       s |s|
    sub x0,a                ;       s |s| - s
    move a,x1
    mpy y1,x1,a
    add x0,a                ;       s'
    move b1,r1
    move a,y1               ;       y1 = a = the sample, x0 = u for the windows
    move x:(r3+$1b),x0
jumpn:
    bra r1                  ;       @to out wsaw wtri wtrap wdbl wpul
; --- Saw: 1 - u
wsaw:
    move x:(r3+$9),b
    sub x0,b
    move b,x1
    mpy y1,x1,a
    bra out
; --- Tri: 2 u, then 2 - 2 u: the doubled word's own wrap, without its sign
wtri:
    move x0,a
    lsl a
    move a1,x1
    tfr x1,a
    abs a
    move a,x1
    mpy y1,x1,a
    bra out
; --- Trap: 1, then 2 - 2 u: twice 1 - u, held at 1 by the move
wtrap:
    move x:(r3+$9),a
    sub x0,a
    asl a
    move a,x1
    mpy y1,x1,a
    bra out
; --- DblSaw: 2 (u mod H)
wdbl:
    move x:(r3+$8),x1
    move x0,a
    and x1,a
    lsl a
    move a1,x1
    mpy y1,x1,a
    bra out
; --- Pulse: 1 - 2 u, none in the second half
wpul:
    move x0,a
    asl a
    move x:(r3+$9),b
    sub a,b
    clr b iflt
    move b,x1
    mpy y1,x1,a
; === Level, at an oscillator's level
out:
    move x:(r3+$a),y1
    move a,x0
    mpy x0,y1,a
    asr #$2,a,a             ;       a quarter of the word
    tfr a,b r3,a
    move x:(r3+$b),x0
    add x0,a
    move a1,r3
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
