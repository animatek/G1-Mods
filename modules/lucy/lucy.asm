; Lucy (G1-Mods, frame16's variant 3): Lucy's Gym, a lane of a clock that works out: a rate of its
; own against the clock, a shape, swing, a Euclidean pattern and dice. One module is one lane; as
; many as are wanted go on one clock. After what the clock and modulation modules of the racks do
; (outputs that divide and multiply a tempo, each with a shape of its own); written new for this
; DSP, no code of anybody's.
;   inputs 0 Clk (the clock, 24 pulses a beat: a rising edge is a pulse), 1 Rst (a rising edge
;   starts the lane again)     output 0 Out
;   parameters Rate, Wave, Width, Phase, Swing, Steps, Fill, Rot, Prob, Loop
; Control rate: a tick is 1/24000 s. It has no tempo of its own and no switch: it follows Clk, as
; the synth's own sequencers do, and stands still when the clock does. The lane keeps its place
; in a pair of steps as 48 bits, as it was at the last pulse: every pulse takes it the same way
; on (Rate's steps a beat over 24, worked out by the knob's routine), so the steps that fall on a
; pulse are on it, and lanes on one clock stay where they started against each other. Between
; two pulses the place goes on by how far into the pulse it is, which is a guess: the ticks the
; last pulse took, kept as their inverse and trimmed at every pulse by where the guess had come
; (twice as far or half as far at most at a time: a new tempo is found in a few pulses). The
; guess never takes the place past the next pulse's: a late pulse is waited for. A start (Rst,
; and the patch's own) puts the lane at its pattern's beginning, less how far into the pulse the
; guess is, so the next pulse takes it on from the beginning (after a clock that stood: from its
; first pulse).
; Swing makes the pair's second step start later (and shorter). At each new step the pattern goes
; one place on: Fill of its Steps sound, spread evenly (the count goes Fill up and Steps down, a
; step sounds when the count is under Fill), starting from Rot's place, which the knobs' routines
; work out; then Prob's dice may silence it. Wave is the shape a sounding step has: Gate (high
; for Width of it), Down, Up, Tri, Sine, Rnd (a random value held), Chaos (the logistic map,
; z = r z (1 - z), a step on at every step that sounds, held) or Glide (the same, going from the
; last value to this step's). A step that does not sound leaves the chaos where it is, and Rnd,
; Chaos and Glide keep their value through it (the other shapes are 0 there). A step has two
; throws of the dice, one for Prob and one for Rnd's value. Width is how wild the chaos is: r
; from 3.25, two values in turn, by four and eight to chaos from about 3.57, to 3.99. With Loop
; on, a pattern's first step starts the lane's dice and its chaos from Loop's number: every
; round of the pattern is the same, for Prob, Rnd, Chaos and Glide.
; A module costs what its dearest tick costs. Every tick keeps whether Clk and Rst have been high
; since their turns, and where they are; a turn takes a rising edge from those (a pulse is lost
; only if it falls and rises again within a round, a clock of more than 3,000 pulses a second),
; and the tick writes the output; the lane's own work is eight turns, one a tick: 0 the clock (a pulse trims the
; guess; else the guess goes on), 1 a start, 2 the place, 3 which step of the pair and how far, 4
; a new step's place in the pattern, 5 its dice, 6 the chaos a step on, 7 the shape and the
; level. So the lane moves 3,000 times a second: an edge is within 333 microseconds of where it
; should be, and lanes on one clock in one patch are in step with each other.
; X data (56 words):
; [0] 1: Clk was high since the clock's turn, [1] Clk now, [2] the same for Rst,,
; [3] and Rst now, [4] this tick's turn, as its distance from the jump,
; [5] Clk at the clock's last turn, [6] Rst at the start's last turn, [7] the pulses so far,
; [8] 64 / the ticks a pulse, as it is guessed, [9] the least that guess may be,
; [10] half of how far into the pulse it is, by that guess,, [11] and its low word, [12] Loop,
; [13] $0343fd: the dice's multiplier, [14] the place less Phase,
; [15] how far into its step the lane is, [16] not 0: the step is a new one,
; [17] 0: the pattern's first step, [18] a new step: whether it sounds, by the pattern and Prob,,
; [19] and its throw for Rnd, [20] the output, [21] the turn after the clock's,
; [22] the turn after the start's, [23] the turn after the place's,
; [24] the turn after the step's, [25] the turn after the pattern's,
; [26] the turn after the dice's, [27] the turn after the chaos's,
; [28] the turn after the shape's, [29] Prob, [30] a new step's throw for Prob,
; [31] Loop's number and the lane's own: a round's first dice, [32] and its chaos,
; [33] the lane: how far a pulse takes it, a 64th of that, a pair of steps 2,,
; [34] and that's low word,, [35] Phase,,
; [36] its place in a pair of steps at the last pulse, -1..1,, [37] and that place's low word,,
; [38] the pulses it has seen,, [39] Swing: where the second step starts,,
; [40] 1 / the first step's length,, [41] a quarter of 1 / the second's,,
; [42] which step of the pair it was in,, [43] Steps,, [44] Fill,, [45] the step of the pattern,,
; [46] the pattern's count at Rot's place,, [47] the pattern's count,, [48] the lane's dice,,
; [49] Width as the chaos's r, a quarter of it,, [50] the chaos's value this step,,
; [51] and the step before,, [52] Rnd's value,, [53] whether the step sounds,, [54] Wave,,
; [55] Width.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.
; No r1 (nor r0, r6, r7, an n or an m): this is control-rate code, run at the main level, and the
; sample interrupt saves only x, y, a, b and r2-r5 (2026-12-14: Lucy jumped by r1, `move x1,r1` /
; `bra r1`, and a sample interrupt between the two came back with an audio module's r1: the DSP ran
; off into nowhere on the Key, Speak with eight Lucy; the docs session's finding). The jumps go by r2,
; which every turn loads afresh.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 101 -> 97 cycles on the chip's dearest way (88 ->
; 86 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move r3,r2
    move #$1,x0
    move x:$0,a             ; @in0  Clk
    tst a x:(r2),b
    add x0,b ifgt
    move b1,x:(r2)+          ;       the ticks Clk has been high since the clock's turn
    move a,x:(r2)+           ;       and Clk now
    move x:$0,a             ; @in1  Rst
    tst a x:(r2),b
    tgt x0,b
    move b1,x:(r2)+          ;       the same for Rst
    move a,x:(r2)+
    move x:(r2)+,x1
    move x1,r2
jumpt:
    bra r2                  ;       @to tclock tstart tplace tstep tpattern tdice tchaos tshape
; === turn 0: the clock. A pulse trims the guess by where it had come and counts; else the guess goes on
tclock:
    move x:(r3+$15),x1
    move x1,x:(r3+$4)
    move x:(r3+$1),a
    move x:(r3+$5),b
    tst b x:(r3),y1         ;       the ticks Clk was high since the last round
    move #$0,b
    teq y1,b                ;       a pulse: high since the last round, and low at it
    tst a #$0,a
    tgt x0,a
    move #$0,x1
    move a1,x:(r3+$5)          ;       Clk at this round
    move x1,x:(r3)
    move x:(r3+$8),y0
    move x:(r3+$a),a
    move x:(r3+$b),a0
    tst b
    ble nopulse
    move #$8,b
    sub y1,b
    move b,x1
    mac x1,y0,a             ;       on by the ticks from the last round to the pulse's edge
    move x:(r3+$7),b
    add #<$1,b
    move a1,x0              ;       h, half of how far it had come by the guess (1/2 is on time)
    move b1,x:(r3+$7)
    mpy -y0,x0,b
    add y0,b
    asl b                   ;       the guess times 2 (1 - h): right at once when it was right, by halves or doubles else
    move x:(r3+$9),x0
    cmp x0,b
    tlt x0,b                ;       never 0: it would stay there
    move b,x0
    move x0,x:(r3+$8)
    mpy x0,y1,a             ;       and how far into this pulse: the ticks since its edge (a pulse is wider than
                            ;       a round, so Clk is still high), by the new guess
    bra kept
nopulse:
    move #$8,x0
    mpy y0,x0,b #$60,x0     ;       the round's eight ticks on by the guess (a tick is GI / 128)
    add b,a
    cmp x0,a
    tgt x0,a                ;       held at 1 1/2: a pulse that late says the guess is twice too fast
kept:
    move a1,x:(r3+$a)
    move a0,x:(r3+$b)
    bra tail
; === turn 1: a start: the pair's beginning, less how far into the pulse it is
tstart:
    move x:(r3+$16),x1
    move x1,x:(r3+$4)
    move x:(r3+$3),a
    move x:(r3+$2),b
    move x:(r3+$6),x1
    sub x1,b                ;       a start: Rst was high since the last round, and low at it
    tst a #$0,a
    tgt x0,a
    move #$0,x1
    move a1,x:(r3+$6)
    move x1,x:(r3+$2)
    tst b
    ble tail
    move x:(r3+$a),a
    asl a
    move x:(r3+$21),y0
    move a,x1               ;       how far into the pulse, held at 1
    mpy x1,y0,b #$80,a
    asl #$6,b,b
    sub b,a                 ;       so the lane is at the beginning now, and the next pulse takes it on from there
    move x:(r3+$7),x0
    move a1,x:(r3+$24)
    move a0,x:(r3+$25)
    move x0,x:(r3+$26)          ;       the pulses so far seen,
    move #$40,x0
    move x0,x:(r3+$2a)           ;       neither step yet,
    move #$7e,x0
    move x0,x:(r3+$2d)           ;       and the pattern's last step, so the next is its first
    bra tail
; === turn 2: the place in a pair of steps, from the pulses and how far into this one
tplace:
    lua (r3+$21),r2
    move x:(r3+$17),x1
    move x1,x:(r3+$4)
    move x:(r2)+,y0
    move x:(r2)+,y1
    move x:(r2)+,x1
    move x:(r2)+,a
    move x:(r2)+,a0
    move x:(r3+$7),x0
    move x:(r2),b
    cmp x0,b
    beq placed
    move y0,b
    move y1,b0
    asl #$6,b,b
    add b,a
    move x0,x:(r2)         ;       a pulse since the last round: the place goes what a pulse takes it on,
    move a1,x:(r3+$24)      ;       wrapped: a pair is -1..1
    move a0,x:(r3+$25)
placed:
    move x:(r3+$a),b
    asl b
    move b,x0               ;       and from there by how far into this pulse it is (held at 1)
    mpy y0,x0,b
    asl #$6,b,b
    add b,a
    move a1,y1
    tfr y1,b
    sub x1,b
    move b1,x:(r3+$e)             ;       the place less Phase (Phase makes it later), wrapped
    bra tail
; === turn 3: which step of the pair, and how far into it: Swing puts the second step's start at SP
tstep:
    move x:(r3+$18),x1
    lua (r3+$27),r2
    move x1,x:(r3+$4)
    move x:(r3+$e),x0
    tfr x0,a x:(r2)+,y1
    sub y1,a x:(r2)+,y0     ;       p - SP: below 0 in the first step
    move x:(r2)+,y1
    blt first
    move a,x0
    mpy x0,y1,a #$7f,b      ;       the second step: (p - SP) / (1 - SP)
    bra which
first:
    tfr x0,b #$80,x0
    sub x0,b                ;       the first: (p + 1) / (1 + SP)
    asr b
    asr b
    clr b b,x0
    mpy y0,x0,a
which:
    asl #$2,a,a
    move x:(r2),x1          ;       the step it was in,
    sub x1,b b1,x:(r2)+     ;       and is in now
    move a,x:(r3+$f)           ;       how far into the step, 0..1
    move b1,x:(r3+$10)           ;       not 0: a new step
    bra tail
; === turn 4: a new step's place in the pattern (Steps, Fill, from Rot)
tpattern:
    move x:(r3+$19),x1
    move x1,x:(r3+$4)
    move x:(r3+$10),a
    tst a
    beq tail
    lua (r3+$2b),r2
    move #$1,y1
    move x:(r2)+,x0
    move x:(r2)+,x1
    move x:(r2),a
    add y1,a
    cmp x0,a
    clr a ifge              ;       past the last: the first
    move a1,x:(r2)+
    move x:(r2)+,y1
    move x:(r2),b
    add x1,b
    cmp x0,b
    sub x0,b ifge           ;       the count, Fill on, less Steps when it gets there
    tst a
    tfr y1,b ifeq           ;       the pattern's first step: the count at Rot's place
    move #$7f,x0
    cmp x1,b b1,x:(r2)+
    move #$0,b
    tlt x0,b
    move a1,x:(r3+$11)
    move b1,x:(r3+$12)          ;       this step is one of the pattern's
    bra tail
; === turn 5: a new step's dice (and with Loop on, a round's first step starts them from Loop's number)
tdice:
    move x:(r3+$1a),x1
    move x1,x:(r3+$4)
    move x:(r3+$10),a
    tst a
    beq tail
    lua (r3+$30),r2
    move x:(r3+$11),a
    tst a
    move x:(r2),x0          ;       the lane's dice
    bne throw
    move x:(r3+$c),a           ;       the pattern's first step, and Loop on: the round's dice start from Loop's
    tst a
    beq throw
    move x:(r3+$1f),x0         ;       number and the lane's own, so every round throws the same,
    move x:(r3+$20),x1
    move x1,x:(r3+$32)            ;       and its chaos from a quarter of that and a quarter (Loop's routine)
throw:
    move x:(r3+$d),x1
    mpy x1,x0,a             ;       x = x * $0343fd: Prob's throw,
    asr a
    move a0,x0
    mpy x1,x0,a             ;       and once more: Rnd's, a throw of its own
    asr a
    move a0,x1
    tfr x1,a a0,x:(r2)+
    abs a
    move a,x:(r3+$13)           ;       Rnd's, 0..1
    tfr x0,a
    abs a
    move a,x:(r3+$1e)          ;       Prob's, 0..1
    bra tail
; === turn 6: a new step's chaos, a step on if it sounds: z = r z (1 - z), r from Width (3.25 to 3.99)
tchaos:
    move x:(r3+$1b),x1
    move x1,x:(r3+$4)
    move x:(r3+$10),a
    tst a
    beq tail
    move x:(r3+$1e),x0
    move #$7f,y1
    mpy x0,y1,a
    move x:(r3+$1d),y1
    move x:(r3+$12),b
    cmp y1,a
    lua (r3+$31),r2
    clr b ifge              ;       Prob says no
    move x:(r3+$13),x1
    move x:(r2)+,y1
    move x:(r2)+,x0
    tfr x0,a x0,x:(r2)-     ;       the step before's (CZP): the same as this step's when it does not sound
    mac -x0,x0,a            ;       z - z z
    move a,x0
    mpy x0,y1,a
    asl #$2,a,a
    tst b x:(r2),x0
    tfr x0,a ifeq           ;       a step that does not sound: the chaos stays where it is
    tfr x1,a a1,x:(r2)+     ;       Rnd's value: the new one when the step sounds, else the one it had; this step's (CZ)
    move (r2)+
    move x:(r2),x0
    tfr x0,a ifeq
    move a1,x:(r2)+
    move b1,x:(r2)+
    bra tail
; === turn 7: the step's shape by Wave (y0 how far into the step, b whether it sounds), and the level
tshape:
    move x:(r3+$1c),x1
    lua (r3+$36),r2
    move x:(r3+$f),y0
    move x:(r3+$35),b
    move x:(r2)+,a          ;       Wave, as its shape's distance from the branch (the knob's routine)
    move x:(r2)+,x0
    move a1,r2
    move x1,x:(r3+$4)
jumpw:
    bra r2                  ;       @to gate down up tri sine rnd chaos glide
rnd:
    move x:(r3+$34),a       ;       5 Rnd: the random value of the last step that sounded, held
    move #$7f,b
    bra level
chaos:
    move x:(r3+$32),a       ;       6 Chaos: the chaos's value, held, through the steps that do not sound too
    move #$7f,b
    bra level
glide:
    move x:(r3+$33),x0      ;       7 Glide: from the last value to this step's (the same two when it does not sound)
    move x:(r3+$32),a
    sub x0,a
    move #$7f,b
    tfr x0,a a,y1
    mac y1,y0,a
    bra level
gate:
    tfr y0,a                ;       0 Gate: high for Width of the step
    cmp x0,a #$0,a
    move #$7f,x0
    tlt x0,a
    bra level
down:
    move #$7f,a             ;       1 Down: from the top to 0
    sub y0,a
    bra level
up:
    tfr y0,a                ;       2 Up
    bra level
tri:
    tfr y0,a #$80,x0        ;       3 Tri: 1 - |2 y - 1|
    asl a
    add x0,a #$7f,x0
    abs a
    neg a
    add x0,a
    bra level
sine:
    tfr y0,a                ;       4 Sine: from 0 up to the top and back, a whole cycle a step
    asl a #$40,x0
    sub x0,a
    move a1,x0              ;       p = 2 y - 1/2, wrapped
    tfr x0,a
    abs a
    tfr x0,a a,y1
    mac -x0,y1,a            ;       p (1 - |p|): a quarter of the parabola the oscillators' sines start from
    asl a #$40,x0
    add x0,a
level:
    move b,y1
    move a,x0
    mpy x0,y1,a             ;       nothing when the step does not sound
    asr a
    asr a                   ;       a quarter of the word: a logic high, a control signal's top
    move a,x:(r3+$14)
; === every tick: the output
tail:
    move x:(r3+$14),b
    lua (r3+$38),r3
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
