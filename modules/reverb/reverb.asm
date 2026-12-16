; Reverb (G1-Mods, frame8's variant 35): a large reverb, for the common area. Four diffusers
; (allpasses) and then a loop of two tanks, each a low-pass, two allpasses and a delay, that
; feed each other; the first diffuser is read at a place that moves and tank 1 reads tank 2's
; delay at one, by two slow waves (0.5 and 0.3 Hz) or by what comes in at Mod 1 and Mod 2.
; It is the reverb of Mutable Instruments' Clouds (Emilie Gillet; MIT) as NM 3.03 Dirty has
; it, the lines 0.13 of Clouds' in length.
;   inputs 0 In L, 1 In R, 2 Mod 1, 3 Mod 2        outputs 0 Left, 1 Right
;   parameters 0 Size, 1 Decay, 2 Bright, 3 Diff, 4 Mix, 5 Mod
; Every sample: the wet sound, a step nearer the last round's (a line from round to round, not a
; held value: a hold's mirrors of the sound round the lines' rate are a hiss at a large Size), mixed
; with In (Mix), left and right; and In L and In R added to their sum since the last round.
; One slow job a sample: lfo (the two waves, and the first diffuser's smear), diffuse (the mean of
; In L and In R over the round, halved, through the four diffusers: what a round cannot carry
; is averaged away, not folded), tank1, tank2, and then wait, 0 to 15 samples
; (Size): a round is 4 to 19 samples, the lines run at 24 kHz down to 5 kHz, so a higher Size
; is a longer and darker room, as a slower tape is. A job leaves the next one's distance from
; the branch, halved, in JN. At the start the job is clear: one word of the X lines and one
; of the Y lines a sample (the loader fills neither), 13 ms, and then the rounds begin.
; A line is read and written at one place that moves down a word a round and from the line's
; first word to its last: what is read there is what was written a line's length ago.
; X data (65 words, then the X lines; the Y data is the Y lines alone):
;   X lines: ap1 16, ap2 23, ap3 34, ap4 55, dap1a 218, dap1b 265, dap2b 219
;   Y lines: del1 452, dap2a 250, del2 593
; [0] the next slow job, as half its distance, [1] the line word to clear next (at the start),
; [2] the X lines' last word, for that, [3] the samples still to wait,
; [4] the samples to wait a round (Size), [5] how far the two slow waves go (Mod), [6] Decay,
; [7] Bright, [8] Diff, [9] Mix, [10] tank 1's low-pass, [11] tank 2's,
; [12] the input after the four diffusers, [13] tank 1's sum, for del1,
; [14] 8: how far the smear's place moves, [15] 12: how far del2's, [16] 580: where del2 is read,
; [17] ap1's end, from r3, [18] its length, [19] del2's end, from r4, [20] its length,
; [21] the X words of all this, lines and all, [22] the Y words,
; [23] wave 1's step a round (Size), [24] its place, [25] wave 1, 0 to 1, [26] the same three,
; [27] for, [28] wave 2, [29] ap1: its first word (from r3), [30] its last, [31] where it is now,
; [32] ap2: its first word (from r3), [33] its last, [34] where it is now,
; [35] ap3: its first word (from r3), [36] its last, [37] where it is now,
; [38] ap4: its first word (from r3), [39] its last, [40] where it is now,
; [41] dap1a: its first word (from r3), [42] its last, [43] where it is now,
; [44] dap1b: its first word (from r3), [45] its last, [46] where it is now,
; [47] del1: its first word (from r4), [48] its last, [49] where it is now,
; [50] dap2a: its first word (from r4), [51] its last, [52] where it is now,
; [53] dap2b: its first word (from r3), [54] its last, [55] where it is now,
; [56] del2: its first word (from r4), [57] its last, [58] where it is now,
; [59] the left side's step a sample, [60] the left side as it sounds,
; [61] the right side's step, [62] the right side as it sounds,
; [63] one by the round's samples (Size),
; [64] In L and In R since the last round, a 32nd of each.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 190 -> 170 cycles on the chip's dearest way (161 ->
; 155 as G1-Emu counts). A comment's part about a word that moved may stand a line off. The distance to the next
; turn's code, which was a number, is written as its labels, #(there-here): the assembler counts it.

    move x:(r3),x0            ;       which slow job
    clr a
    move x0,a1
    lsr #$f,a               ;       twice what is kept
    move a1,r1
jump:
    bra r1                  ;       @to clear lfo diffuse tank1 tank2 wait
    nop                     ;       (a job lies an even number of words from the branch)
; --- at the start: the lines cleared, a word of each a sample (X has fewer: its last again)
clear:
    move x:(r3+$1),a
    move r3,x1
    move a1,y0
    move x:(r3+$2),x0
    cmp x0,a
    tgt x0,a
    add x1,a
    add #<$3f,a
    add #<$2,a              ;       past the words by name
    move #(clear-jump)/2,x1 
    move a1,r1
    move r4,a
    add y0,a
    move #(lfo-jump)/2,y1 
    move a1,r2
    clr b
    tfr y0,a
    sub #<$1,a
    move b,x:(r1)
    move b,y:(r2)
    tfr x1,b
    tmi y1,b                ;       all of them done: the rounds begin
    move a1,x:(r3+$1)
    move b1,x:(r3)
    bra relay
    nop                     ;       (a job lies an even number of words from the branch)
; --- the two slow waves, and the smear: the first diffuser read 2 to 10 words on, between two
;     samples, and that written 13 words on
lfo:
    lua (r3+$17),r2
    move x:(r2)+,x0
    move x:(r2),a
    add x0,a
    move x:(r3+$5),x0
    move a1,x:(r2)+        ;       its place, -1 to 1 a turn
    move a1,y1
    tfr y1,a
    abs a                   ;       a triangle, 0 to 1 and back in a turn
    move x:$0,y1            ; @in2  Mod 1
    move a,y0
    mpy y0,x0,a             ;       by Mod
    add y1,a
    add y1,a                ;       and twice the input
    tst a
    clr a iflt
    move a,y0               ;       held within 0 and 1
    move y0,x:(r2)+
    move x:(r2)+,x0
    move x:(r2),a
    add x0,a
    move x:(r3+$5),x0
    move a1,x:(r2)+        ;       its place, -1 to 1 a turn
    move a1,y1
    tfr y1,a
    abs a                   ;       a triangle, 0 to 1 and back in a turn
    move x:$0,y1            ; @in3  Mod 2
    move a,y0
    mpy y0,x0,a             ;       by Mod
    add y1,a
    add y1,a                ;       and twice the input
    tst a
    clr a iflt
    move a,y0               ;       held within 0 and 1
    move y0,x:(r2)+
    move x:(r3+$19),y0
    move x:(r3+$e),x0
    mpy y0,x0,a             ;       a1 = the whole words, a0 the part
    move r3,x1
    move a0,b
    lsr b
    move x:(r3+$1f),x0
    move b1,y1              ;       y1 = the part of a sample
    add x0,a
    add #<$2,a
    move x:(r3+$11),x0
    move x:(r3+$12),y0
    cmp x0,a
    sub y0,a ifge           ;       past the line's end: round
    tfr a,b
    add #<$1,b              ;       the sample after it
    cmp x0,b
    sub y0,b ifge
    add x1,a
    add x1,b
    move a1,r1
    move b1,r2
    move x:(r1),x0
    move x:(r2),a
    sub x0,a
    move a,y0
    mpy y1,y0,a
    add x0,a                ;       between the two samples
    move x:(r3+$11),x0
    move a,y1
    move x:(r3+$1f),a
    add #<$d,a
    move x:(r3+$12),y0
    cmp x0,a
    sub y0,a ifge
    add x1,a
    move a1,r1
    move #(diffuse-jump)/2,x1 
    move y1,x:(r1)
    move x1,x:(r3)
    bra relay
; --- the mean of In L and In R over the round, halved, through the four diffusers
diffuse:
    lua (r3+$3f),r2
    clr a
    move x:(r2)+,y1         ;       one by the round's samples
    move x:(r2),x1          ;       In L and In R of every sample since the last round, a 32nd of each
    mpy y1,x1,b
    asl #$4,b,b             ;       their mean, halved
    move a,x:(r2)
    lua (r3+$1d),r2
    move x:(r3+$8),x0
    move r3,x1
    move x:(r2)+,y0
    move x:(r2)+,y1
    move x:(r2),a
    add x1,a
    move a1,r1              ;       ap1, where it is now
    sub x1,a
    sub #<$1,a
    cmp y0,a
    tlt y1,a                ;       below its first word: its last
    move a1,x:(r2)+
    move x:(r1),y0          ;       what leaves the line
    mac y0,x0,b
    move b,y1               ;       (never past full scale)
    move y1,x:(r1)          ;       what goes in
    tfr y0,b
    mac -x0,y1,b
    move x:(r2)+,y0
    move x:(r2)+,y1
    move x:(r2),a
    add x1,a
    move a1,r1              ;       ap2, where it is now
    sub x1,a
    sub #<$1,a
    cmp y0,a
    tlt y1,a                ;       below its first word: its last
    move a1,x:(r2)+
    move x:(r1),y0          ;       what leaves the line
    mac y0,x0,b
    move b,y1               ;       (never past full scale)
    move y1,x:(r1)          ;       what goes in
    tfr y0,b
    mac -x0,y1,b
    move x:(r2)+,y0
    move x:(r2)+,y1
    move x:(r2),a
    add x1,a
    move a1,r1              ;       ap3, where it is now
    sub x1,a
    sub #<$1,a
    cmp y0,a
    tlt y1,a                ;       below its first word: its last
    move a1,x:(r2)+
    move x:(r1),y0          ;       what leaves the line
    mac y0,x0,b
    move b,y1               ;       (never past full scale)
    move y1,x:(r1)          ;       what goes in
    tfr y0,b
    mac -x0,y1,b
    move x:(r2)+,y0
    move x:(r2)+,y1
    move x:(r2),a
    add x1,a
    move a1,r1              ;       ap4, where it is now
    sub x1,a
    sub #<$1,a
    cmp y0,a
    tlt y1,a                ;       below its first word: its last
    move a1,x:(r2)+
    move x:(r1),y0          ;       what leaves the line
    mac y0,x0,b
    move b,y1               ;       (never past full scale)
    move y1,x:(r1)          ;       what goes in
    tfr y0,b
    mac -x0,y1,b
    move #(tank1-jump)/2,x1 
    move b,x:(r3+$c)
    move x1,x:(r3)
    bra audio
relay:
    bra audio               ;       (the first jobs are too far from the end for a branch of one word)
    nop                     ;       (a job lies an even number of words from the branch)
; --- tank 1: the diffused input and Decay of tank 2's delay, read 580 to 592 words on between
;     two samples; the low-pass, two allpasses; its sum is kept for del1 and is the left wet sound
tank1:
    move x:(r3+$1c),y0
    move x:(r3+$f),x0
    mpy y0,x0,a
    move r4,x1
    move a0,b
    lsr b
    move x:(r3+$3a),x0
    move b1,y1              ;       y1 = the part of a sample
    add x0,a
    move x:(r3+$10),x0
    add x0,a
    move x:(r3+$13),x0
    move x:(r3+$14),y0
    cmp x0,a
    sub y0,a ifge           ;       past the line's end: round
    tfr a,b
    add #<$1,b              ;       the sample after it
    cmp x0,b
    sub y0,b ifge
    add x1,a
    add x1,b
    move a1,r1
    move b1,r2
    move x:(r3+$6),x1
    move y:(r1),x0
    move y:(r2),a
    sub x0,a
    move a,y0
    mpy y1,y0,a
    add x0,a
    move x:(r3+$a),y1
    move a,y0
    mpy x1,y0,b
    move x:(r3+$c),y0
    add y0,b
    sub y1,b
    move x:(r3+$7),x0
    move b,y0
    mpy y0,x0,b
    add y1,b                ;       the low-pass: it goes Bright of the way
    lua (r3+$29),r2
    move x:(r3+$8),x0
    move r3,x1
    move x:(r2)+,y0
    move x:(r2)+,y1
    move x:(r2),a
    add x1,a
    move b,x:(r3+$a)
    move a1,r1              ;       dap1a, where it is now
    sub x1,a
    sub #<$1,a
    cmp y0,a
    tlt y1,a                ;       below its first word: its last
    move a1,x:(r2)+
    move x:(r1),y0          ;       what leaves the line
    mac -y0,x0,b
    move b,y1               ;       (never past full scale)
    move y1,x:(r1)          ;       what goes in
    tfr y0,b
    mac x0,y1,b
    move x:(r2)+,y0
    move x:(r2)+,y1
    move x:(r2),a
    add x1,a
    move a1,r1              ;       dap1b, where it is now
    sub x1,a
    sub #<$1,a
    cmp y0,a
    tlt y1,a                ;       below its first word: its last
    move a1,x:(r2)+
    move x:(r1),y0          ;       what leaves the line
    mac y0,x0,b
    move b,y1               ;       (never past full scale)
    move y1,x:(r1)          ;       what goes in
    tfr y0,b
    mac -x0,y1,b
    move x:(r3+$3c),x0      ;       the left side as it sounds now
    move b,x:(r3+$d)
    asl b
    sub x0,b
    move x:(r3+$3f),y1      ;       one by the round's samples
    move b,x1
    mpy y1,x1,b
    move #(tank2-jump)/2,x1 
    move b,x:(r3+$3b)       ;       its step a sample: at this round's sound when the next one comes
    move x1,x:(r3)
    bra audio
    nop                     ;       (a job lies an even number of words from the branch)
; --- how many samples to wait
wait:
    move x:(r3+$3),a
    sub #<$1,a
    move #(wait-jump)/2,x1 
    move #(lfo-jump)/2,y1 
    tfr x1,b
    tle y1,b
    move a1,x:(r3+$3)
    move b1,x:(r3)
    bra audio
    nop                     ;       (a job lies an even number of words from the branch)
; --- tank 2: del1 gives what it holds and takes tank 1's sum; the diffused input and Decay of
;     what del1 gave, the low-pass, two allpasses, into del2; the right wet sound
tank2:
    lua (r3+$2f),r2
    move r4,x1
    move x:(r2)+,y0
    move x:(r2)+,y1
    move x:(r2),a
    add x1,a
    move x:(r3+$6),x0
    sub x1,a a1,r1          ;       del1, where it is now
    sub #<$1,a
    cmp y0,a
    tlt y1,a                ;       below its first word: its last
    move y:(r1),y0
    move x:(r3+$d),y1
    mpy y0,x0,b a1,x:(r2)+
    move x:(r3+$c),y0
    add y0,b y1,y:(r1)
    move x:(r3+$b),y1
    sub y1,b
    move x:(r3+$7),x0
    move b,y0
    mpy y0,x0,b
    add y1,b x:(r2)+,y0     ;       the low-pass: it goes Bright of the way
    move x:(r3+$8),x0
    move x:(r2)+,y1
    move x:(r2),a
    add x1,a
    move b,x:(r3+$b)
    sub x1,a a1,r1          ;       dap2a, where it is now
    sub #<$1,a
    cmp y0,a
    tlt y1,a                ;       below its first word: its last
    move y:(r1),y0          ;       what leaves the line
    mac y0,x0,b a1,x:(r2)+
    move b,y1               ;       (never past full scale)
    tfr y0,b y1,y:(r1)      ;       what goes in
    mac -x0,y1,b r3,x1
    move x:(r2)+,y0
    move x:(r2)+,y1
    move x:(r2),a
    add x1,a
    sub x1,a a1,r1          ;       dap2b, where it is now
    sub #<$1,a
    cmp y0,a
    tlt y1,a                ;       below its first word: its last
    move a1,x:(r2)+
    move x:(r1),y0          ;       what leaves the line
    mac -y0,x0,b
    move b,y1               ;       (never past full scale)
    tfr y0,b y1,x:(r1)      ;       what goes in
    mac x0,y1,b r4,x1
    move x:(r2)+,y0
    move x:(r2)+,y1
    move x:(r2),a
    add x1,a
    sub x1,a a1,r1          ;       del2, where it is now
    sub #<$1,a
    cmp y0,a
    tlt y1,a                ;       below its first word: its last
    move b,y1
    asl b a1,x:(r2)+
    move x:(r3+$3e),x0      ;       the right side as it sounds now
    sub x0,b y1,y:(r1)
    move x:(r3+$4),a
    move b,x1
    move x:(r3+$3f),y1
    mpy y1,x1,b
    move a1,x:(r3+$3)
    move b,x:(r3+$3d)       ;       its step a sample
    tst a #(wait-jump)/2,x1
    tfr x1,b #(lfo-jump)/2,y1
    teq y1,b                ;       no wait: the next round at once
    move b1,x:(r3)
; === every sample
audio:
    lua (r3+$3b),r2
    move x:(r3+$9),y0
    move x:(r2)+,a
    move x:(r2),x0
    add x0,a                ;       the wet sound, a step nearer this round's
    move x:$0,x0            ; @in0  In L
    sub x0,a a,x:(r2)+
    move x:(r2)+,b
    move a,x1
    mpy x1,y0,a x0,y1       ;       In L, for the mean
    add x0,a                ;       In, and Mix of the way to the wet
    move x:(r2),x0
    add x0,b a,x:$0         ; @out0  the wet sound, a step nearer this round's; Left
    move x:$0,x0            ; @in1  In R
    sub x0,b b,x:(r2)+
    move x:(r2)+,x1         ;       (past one by the round's samples)
    move b,x1
    mpy x1,y0,b
    add x0,b x0,a           ;       In, and Mix of the way to the wet
    add y1,a x:(r2),x1
    asr #$5,a,a             ;       a 32nd of In L and In R
    add x1,a
    move x:(r3+$16),x0
    move a,x:(r2)           ;       with those since the last round
    move r4,a
    add x0,a
    move x:(r3+$15),x0
    move a1,r4              ;       r4 past the Y lines
    move r3,a
    add x0,a
    move a1,r3              ;       r3 past the data and the X lines
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out1 Right
