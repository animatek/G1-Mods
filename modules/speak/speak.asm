; Speak (G1-Mods, frame8's variant 37): speech from LPC frames, as the talking chips of the
; seventies made it.
;   inputs 0 Trig, 1 Pitch CV        output 0 Out
;   parameters 0 Phrase, 1 Speed, 2 Pitch, 3 Loop, 4 Level
; Audio rate. A phrase is up to 100 frames of 20 ms, five words a frame, and travels with the
; instance: the gain (a byte) and the pitch (16 bits: the phase's step a tick, f / 8000; 0 for a
; frame without voice) in the first word, then ten reflection coefficients as signed bytes, three
; a word, the low byte first. Phrase's routine sends the phrase's 500 words here when the patch
; is linked and when the knob moves (g1rom.bank_param).
; The decoder ticks at 8 kHz, every twelfth sample. A tick: the frame's phase moves by Speed /
; 160 and at 1 the next frame is taken (after the last: the first again with Loop on, else the
; gain goes to 0); otherwise the gain and the ten coefficients move a 32nd of their way to the
; frame's. The excitation is a pulse of 32 samples started at each turn of the pitch's phase (the
; frame's step times Pitch's ratio and 2^ the Pitch CV, a semitone a unit, four octaves either
; way), or noise at half the word, times the gain. A lattice of ten stages filters it (from the
; tenth down: f -= K b, the stage's memory = the one before + K f); its value is held for the
; twelve samples and a one-pole low-pass at 0.2 rounds the steps, with what a held value leaves
; above 4 kHz: the chips' sound. Out is that times Level, a quarter of the word.
; A rising Trig (past 0.1) starts the phrase at its first frame.
; A tick's work is eight jobs, one a sample, so a sample costs a job and not the tick: the frame,
; the coefficients in two halves (taken or moved), the pitch, the excitation, the lattice in two
; halves, and five samples of nothing. A job leaves the next one's distance in word 0.
; X data (52 words, then 10 coefficients to go to, the 10 in use, the lattice's 11, the
; pulse's 32 and the phrase's 500):
; [0] the next job, as its distance from the jump, [1] Speed's ratio, [2] Pitch's ratio,
; [3] Loop, [4] Level, [5] the tick's output, held, [6] the output's low-pass,
; [7] the pitch's phase, [8] the pulse's next sample, [9] the frame's phase, [10] the frame,
; [11] 1 while a phrase runs, [12] Trig was high, [13] the noise, [14] the gain to go to,
; [15] the frame's pitch, a step a tick (0: no voice), [16] the gain,
; [17] the pitch's step a tick, with Pitch and its CV,
; [18] the filter's value between two jobs, halved, [19] where a frame to take is (0: none),
; [20] the idle samples left, [21] scratch, [22] scratch, [23] 0.1: Trig's threshold, [24] 1,
; [25] 1 less a 1024th: where the frame's phase has turned, [26] 0.8, [27] 1/32, [28] 0.2,
; [29] 0.5, [30] 2^f - 1: its cubic,, [31] its square,, [32] its line, [33] $0FFFFF, [34] 2/3,
; [35] 0.5: four octaves, [36] $FF, [37] $FF0000, [38] the noise's taps,
; [39] the frames of a phrase, [40] the words of all this data,
; [41] where the coefficients to go to are, from the module's first word (the coefficients and the filter's memory follow),
; [42] where the pulse is, [43] where the phrase is, [44] the jobs' distances: the frame's,,
; [45] the first half of the coefficients,, [46] the second,, [47] the pitch,,
; [48] the excitation,, [49] the filter's first half,, [50] its second,, [51] idling.
; r1 and r2 get their addresses through an accumulator: the n registers are not a module's.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 168 -> 163 cycles on the chip's dearest way (142 ->
; 141 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,x0            ; @in0  x0 = Trig
    move x:(r3+$17),x1
    tfr x0,a
    cmp x1,a
    ble tlow
    move x:(r3+$c),a
    tst a
    bne tdone               ;       it was high already
    move x:(r3+$18),x1
    move x1,x:(r3+$c)
    move x1,x:(r3+$b)
    move x1,x:(r3+$9)            ;       the frame's phase at 1: the next tick takes a frame,
    clr a
    sub #<$1,a
    move x:(r3+$26),x1
    move a1,x:(r3+$a)           ;       the one after -1
    move x1,x:(r3+$d)          ;       the noise from its beginning: a Trig sounds the same each time
    move x:(r3+$2c),x1
    move x1,x:(r3)            ;       and that tick is now
    bra tdone
tlow:
    clr a
    move a,x:(r3+$c)
tdone:
    move x:(r3),a
    move a1,r1
jump:
    bra r1                  ;       @to frame par1 par2 pitch excite lat1 lat2 idle
; --- the frame: its phase moves by Speed / 160; at 1 the next frame's place, or the phrase's end
frame:
    clr a
    move x:(r3+$1),x0
    move a,x:(r3+$13)
    move x:(r3+$1a),y0
    mpy y0,x0,a
    move x:(r3+$9),b
    add a,b
    move x:(r3+$19),x1          ;       (a hair below 1: the steps' rounding must not cost a tick)
    cmp x1,b
    blt fkeep
    move x:(r3+$18),x1
    sub x1,b
    move x:(r3+$b),a
    move b,x:(r3+$9)
    tst a
    beq fend                ;       no phrase runs
    move x:(r3+$a),a
    add #<$1,a
    move x:(r3+$27),x1
    cmp x1,a
    blt ftake
    move x:(r3+$3),b
    tst b
    beq fstop
    clr a                   ;       Loop: the first frame again
ftake:
    tfr a,b
    asl #$2,b,b
    add a,b                 ;       five words a frame
    move x:(r3+$2b),x1
    add x1,b
    move a1,x:(r3+$a)
    move b1,x:(r3+$13)
    bra fend
fstop:
    clr a
    move a,x:(r3+$b)
    move a,x:(r3+$e)             ;       the gain goes to 0
    move a,x:(r3+$f)
    bra fend
fkeep:
    move b,x:(r3+$9)
fend:
    move x:(r3+$2d),x1
    move x1,x:(r3)
    bra relay
; --- the gain, the pitch and the first six coefficients of a frame taken; else the gain and the
;     first five coefficients a 32nd of their way
par1:
    move x:(r3+$13),a
    tst a
    beq move1
    move r3,b
    add a,b
    move x:(r3+$29),x1
    move b1,r1              ;       r1 -> the frame's words
    move r3,b
    add x1,b
    move x:(r3+$24),x1
    move x:(r1)+,a          ;       the gain, a byte, and the pitch above it
    tfr a,b b1,r2           ;       r2 -> the coefficients to go to
    and x1,b
    lsl #$f,b               ;       the gain / 256
    lsr #$8,a
    lsl #$7,a               ;       the pitch / 65536
    move b1,x:(r3+$e)
    move a1,x:(r3+$f)
    move x:(r1)+,a
    tfr a,b
    lsl #$10,b
    move x:(r3+$25),x1
    tfr a,b b1,x:(r2)+
    lsl #$8,b
    and x1,b
    and x1,a
    move b1,x:(r2)+
    move a1,x:(r2)+
    move x:(r1)+,a
    tfr a,b
    lsl #$10,b
    tfr a,b b1,x:(r2)+
    lsl #$8,b
    and x1,b
    and x1,a
    move b1,x:(r2)+
    move a1,x:(r2)+
    bra p1end
move1:
    move x:(r3+$1b),x1
    move x:(r3+$e),a
    move x:(r3+$10),b
    sub b,a
    move x:(r3+$29),x0
    move a,y0
    mpy x1,y0,a
    add a,b
    move b,x:(r3+$10)
    move r3,b
    add x0,b
    move b1,r1              ;       r1 -> the coefficients to go to
    add #<$a,b
    move b1,r2              ;       r2 -> the coefficients
    move x:(r1)+,a          ;       where it is to go
    move x:(r2),b
    sub b,a
    move a,y0
    mpy x1,y0,a
    add a,b
    move b,x:(r2)+
    move x:(r1)+,a          ;       where it is to go
    move x:(r2),b
    sub b,a
    move a,y0
    mpy x1,y0,a
    add a,b
    move b,x:(r2)+
    move x:(r1)+,a          ;       where it is to go
    move x:(r2),b
    sub b,a
    move a,y0
    mpy x1,y0,a
    add a,b
    move b,x:(r2)+
    move x:(r1)+,a          ;       where it is to go
    move x:(r2),b
    sub b,a
    move a,y0
    mpy x1,y0,a
    add a,b
    move b,x:(r2)+
    move x:(r1)+,a          ;       where it is to go
    move x:(r2),b
    sub b,a
    move a,y0
    mpy x1,y0,a
    add a,b
    move b,x:(r2)+
p1end:
    move x:(r3+$2e),x1
    move x1,x:(r3)
    bra relay
; --- the frame's last four coefficients, or the last five a 32nd of their way
par2:
    move x:(r3+$13),a
    tst a
    beq move2
    add #<$3,a
    move r3,b
    add a,b
    move x:(r3+$29),x1
    move b1,r1
    move r3,b
    add x1,b
    add #<$6,b
    move x:(r1)+,a
    tfr a,b b1,r2
    lsl #$10,b
    move x:(r3+$25),x1
    tfr a,b b1,x:(r2)+
    lsl #$8,b
    and x1,b
    and x1,a
    move b1,x:(r2)+
    move a1,x:(r2)+
    move x:(r1)+,a
    lsl #$10,a
    move a1,x:(r2)+
    bra p2end
move2:
    move r3,b
    move x:(r3+$29),x0
    add x0,b
    add #<$5,b
    move x:(r3+$1b),x1
    move b1,r1
    add #<$a,b
    move b1,r2
    move x:(r1)+,a          ;       where it is to go
    move x:(r2),b
    sub b,a
    move a,y0
    mpy x1,y0,a
    add a,b
    move b,x:(r2)+
    move x:(r1)+,a          ;       where it is to go
    move x:(r2),b
    sub b,a
    move a,y0
    mpy x1,y0,a
    add a,b
    move b,x:(r2)+
    move x:(r1)+,a          ;       where it is to go
    move x:(r2),b
    sub b,a
    move a,y0
    mpy x1,y0,a
    add a,b
    move b,x:(r2)+
    move x:(r1)+,a          ;       where it is to go
    move x:(r2),b
    sub b,a
    move a,y0
    mpy x1,y0,a
    add a,b
    move b,x:(r2)+
    move x:(r1)+,a          ;       where it is to go
    move x:(r2),b
    sub b,a
    move a,y0
    mpy x1,y0,a
    add a,b
    move b,x:(r2)+
p2end:
    move x:(r3+$2f),x1
    move x1,x:(r3)
relay:
    bra audio
; --- the pitch's step: the frame's times Pitch's ratio times 2^ the CV (a semitone a unit)
pitch:
    move x:(r3+$f),a
    tst a
    beq pend                ;       no voice
    move a,x0
    move x:(r3+$2),y0
    mpy y0,x0,a
    asl #$7,a,a
    move x:$0,y1            ; @in1  y1 = Pitch CV
    move a,x:(r3+$15)
    move x:(r3+$22),x1
    mpy y1,x1,a
    asl #$2,a,a             ;       octaves / 8
    move x:(r3+$23),x1
    cmp x1,a
    tgt x1,a                ;       four octaves up at most
    neg a
    cmp x1,a
    tgt x1,a
    neg a                   ;       and down
    add x1,a                ;       (octaves + 4) / 8, in 0..1
    move x:(r3+$21),x1
    move a,x0
    asr #$14,a,a            ;       the whole octaves, 0..8
    add #<$1,a
    move x:(r3+$20),y1
    move a1,x:(r3+$16)
    move x0,a
    and x1,a
    lsl #$3,a               ;       f, the rest of an octave
    move x:(r3+$1f),x1
    move a1,x0
    mpy x0,y1,b
    add x1,b
    move x:(r3+$1e),x1
    move b,y1
    mpy x0,y1,b
    add x1,b
    move x:(r3+$1d),x1
    move b,y1
    mpy x0,y1,b
    asr b
    add x1,b                ;       2^(f - 1)
    move x:(r3+$15),x0
    move b,y0
    mpy y0,x0,a
    move x:(r3+$16),x1
    asl x1,a,a
    asr #$4,a,a
    move a,x:(r3+$11)
pend:
    move x:(r3+$30),x1
    move x1,x:(r3)
    bra audio
; --- the excitation: the pulse, started at each turn of the pitch's phase, or noise; times the gain
excite:
    move x:(r3+$f),a
    tst a
    beq noise
    move x:(r3+$7),b
    move x:(r3+$11),a
    add a,b
    move x:(r3+$18),x1
    cmp x1,b
    blt same
    clr a
    sub x1,b
    move a,x:(r3+$8)             ;       a new period: the pulse starts
same:
    move b,x:(r3+$7)
    move x:(r3+$8),a
    cmp #<$20,a
    bge quiet
    tfr a,b
    add #<$1,b
    move x:(r3+$2a),x1
    move b1,x:(r3+$8)
    move r3,b
    add a,b
    add x1,b
    move b1,r1
    move x:(r3+$10),y0
    move x:(r1),x0          ;       the pulse's sample
    bra drive
quiet:
    clr a
    move x:(r3+$10),y0
    move a,x0
    bra drive
noise:
    move x:(r3+$d),a
    lsr a
    move x:(r3+$26),x1
    eor x1,a ifcs
    move x:(r3+$1d),x0
    move a1,x:(r3+$d)
    tfr x0,b
    neg b
    lsr a                   ;       the new low bit: + or - a half
    tfr x0,b ifcs
    move x:(r3+$10),y0
    move b,x0
drive:
    mpy y0,x0,a
    asr a
    move x:(r3+$31),x1
    move a,x:(r3+$12)
    move x1,x:(r3)
    bra audio
; --- the lattice, stages 10 to 6
lat1:
    move r3,b
    move x:(r3+$29),x1
    add x1,b
    add #<$13,b
    move b1,r1              ;       r1 -> the tenth coefficient
    add #<$b,b
    move b1,r2              ;       r2 -> the tenth stage's memory
    move x:(r3+$12),a
    asl a x:(r1)-,x1        ;       the coefficient
    move x:(r2-$1),y1       ;       the memory before it
    mpy y1,x1,b
    sub b,a
    move a,x0
    mpy x1,x0,b
    add y1,b
    move b,x:(r2)-
    move x:(r1)-,x1         ;       the coefficient
    move x:(r2-$1),y1       ;       the memory before it
    mpy y1,x1,b
    sub b,a
    move a,x0
    mpy x1,x0,b
    add y1,b
    move b,x:(r2)-
    move x:(r1)-,x1         ;       the coefficient
    move x:(r2-$1),y1       ;       the memory before it
    mpy y1,x1,b
    sub b,a
    move a,x0
    mpy x1,x0,b
    add y1,b
    move b,x:(r2)-
    move x:(r1)-,x1         ;       the coefficient
    move x:(r2-$1),y1       ;       the memory before it
    mpy y1,x1,b
    sub b,a
    move a,x0
    mpy x1,x0,b
    add y1,b
    move b,x:(r2)-
    move x:(r1)-,x1         ;       the coefficient
    move x:(r2-$1),y1       ;       the memory before it
    mpy y1,x1,b
    sub b,a
    move a,x0
    mpy x1,x0,b
    add y1,b
    asr a
    move b,x:(r2)-
    move a,x:(r3+$12)
    move x:(r3+$32),x1
    move x1,x:(r3)
    bra audio
; --- stages 5 to 1; the value is held
lat2:
    move r3,b
    move x:(r3+$29),x1
    add x1,b
    add #<$e,b
    move b1,r1              ;       r1 -> the fifth coefficient
    add #<$b,b
    move b1,r2              ;       r2 -> the fifth stage's memory
    move x:(r3+$12),a
    asl a x:(r1)-,x1        ;       the coefficient
    move x:(r2-$1),y1       ;       the memory before it
    mpy y1,x1,b
    sub b,a
    move a,x0
    mpy x1,x0,b
    add y1,b
    move b,x:(r2)-
    move x:(r1)-,x1         ;       the coefficient
    move x:(r2-$1),y1       ;       the memory before it
    mpy y1,x1,b
    sub b,a
    move a,x0
    mpy x1,x0,b
    add y1,b
    move b,x:(r2)-
    move x:(r1)-,x1         ;       the coefficient
    move x:(r2-$1),y1       ;       the memory before it
    mpy y1,x1,b
    sub b,a
    move a,x0
    mpy x1,x0,b
    add y1,b
    move b,x:(r2)-
    move x:(r1)-,x1         ;       the coefficient
    move x:(r2-$1),y1       ;       the memory before it
    mpy y1,x1,b
    sub b,a
    move a,x0
    mpy x1,x0,b
    add y1,b
    move b,x:(r2)-
    move x:(r1)-,x1         ;       the coefficient
    move x:(r2-$1),y1       ;       the memory before it
    mpy y1,x1,b
    sub b,a
    move a,x0
    mpy x1,x0,b
    add y1,b
    clr b b,x:(r2)-
    move a,x:(r2)           ;       the first memory is the value itself
    move a,x:(r3+$5)
    add #<$5,b
    move x:(r3+$33),x1
    move b1,x:(r3+$14)
    move x1,x:(r3)
    bra audio
; --- five samples of nothing
idle:
    move x:(r3+$14),a
    sub #<$1,a
    move a1,x:(r3+$14)
    bgt audio
    move x:(r3+$2c),x1
    move x1,x:(r3)
; --- every sample: the held value through the low-pass, times Level
audio:
    move x:(r3+$5),a
    move x:(r3+$6),b
    sub b,a
    move a,y0
    move x:(r3+$1c),x1
    mpy x1,y0,a
    add a,b
    move x:(r3+$4),y0
    move b,x:(r3+$6)
    move b,x0
    mpy y0,x0,a r3,b
    move x:(r3+$28),x0
    add x0,b
    asr #$2,a,a             ;       a quarter of the word
    move b1,r3              ;       r3 -> past the data
    nop                     ;       the next module's word 0 goes here
    move a,x:$0             ; @out0 Out
