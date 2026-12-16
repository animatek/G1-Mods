; Hat9 (G1-Mods, frame8's variant 29): two short recordings, a closed and an open hi-hat, kept in
; the module's own Y data as samples of two to four bits and played back as pulses: what the
; TR-909 does with its hi-hat ROM, with less. The recordings are whatever bank the build was given
; (modules/hat9/bank.json: this repository's is made of Hat8's recipe).
;   inputs 0 Trig, 1 Accent, 2 Open        output 0 Out
;   parameters 0 Tune, 1 Decay, 2 Open, 3 Bright, 4 Accent, 5 Level
; A sample is the bank's bits (b: 2, 3 or 4), 24 / b a word, the first in the word's top: its
; code c, two's complement, is (c + 0.5) / 2^(b - 1); the mask, the half step, the shift and the
; samples a word are X words the build sets from the bank. A recording was made flat before it
; was cut; its level over time is a word every 256 samples (the bank's gain is in them), which the
; player follows through a low-pass, and on top of it an envelope of ours falls as Decay (closed)
; or Open (open) says. A recording has its own rate (16 kHz in the banks made here); Tune scales
; it. A recording may keep only its first words and play its last ones again and again (a loop)
; until its levels end: when the word pointer reaches the stored end it goes back by the loop's
; words (none: it does not).
; Two turns take the samples in pairs:
;   E  the phase moves by a step; when it passes half, the next sample of the word being played
;      (none: the end); and the pulse's value, the sample by level, envelope and Level, for
;      Bright's count of samples
;   T  Trig (looked at here: a trigger must last two samples): a strike sets the envelope, higher
;      with the Accent input by the Accent knob's share, and picks the closed or the open
;      recording by the Open input; the turn after sets its pointers and rate; else one thing:
;      the next word of samples if the last is played, or the next level if one is due (every
;      256 samples), or the level and the envelope move.
; The dearest sample is what a module is charged, so what need not happen at once is put off
; a turn, and turn T does one thing at a time. The strike, T's dearest way, is written last
; and falls into the end.
; Every sample the pulse is the output while its count lasts, and nothing after: a short pulse
; keeps what a low rate folds over, which is a hat's top (held values lose it).
; The samples and the levels are the module's Y words, from r4 on; a pointer is the word's own
; address.
; X data (46 words):
; [0] whose turn it was, [1] 1, [2] 0.4 of the Accent knob, [3] 0.6: a plain strike,
; [4] the playing rate (Tune), [5] the closed hat's decay a turn (Decay),
; [6] the open one's (Open), [7] 256, [8] the Y words,
; [9] where the next word of samples is, [10] the words left, [11] where the next level is,
; [12] the closed hat: its samples' place in Y,, [13] the words it plays,, [14] its levels' place,,
; [15] its rate,, [16] where its stored words end,, [17] its loop's words,
; [18] the open hat: the same, [19] six, [20] words, [21] again, [22] for, [23] it,
; [24] a strike's recording, to be set up, [25] Trig's last value, [26] a level is due,
; [27] the level to go to, [28] the decay in use, [29] the phase's step a turn,
; [30] the phase, half a stored sample's time, [31] the samples left in the word,
; [32] the word being played, [33] the samples to the next level, [34] the level,
; [35] the envelope of ours, [36] Level, [37] the pulse's length in samples (Bright),
; [38] the pulse's value, [39] the pulse's samples left, [40] a sample's mask,
; [41] half a step, [42] the bits a sample, [43] the samples a word,
; [44] where the stored words of the recording playing end, [45] its loop's words.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 110 -> 103 cycles on the chip's dearest way (97 ->
; 95 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:(r3),x0            ;       whose turn it was
    tfr x0,a
    add #<$1,a
    and #<$1,a
    tst a a1,x:(r3)
    beq turne
; === T: a strike, its recording a turn later, or the level and the envelope
    lua (r3+$18),r2
    move x:(r2)+,a
    tst a
    bne load                ;       a strike's recording waits
    move x:$0,y1            ; @in0  y1 = Trig
    move x:(r2),a          ;       a = its last value
    tst a y1,x:(r2)+
    bgt nohit               ;       Trig was high already
    tfr y1,a
    tst a
    bgt strike              ;       Trig has gone high
; --- one thing a turn: the next word of samples when the last is played, or the next level when
;     one is due, or the level through its low-pass and the envelope of ours a step down
nohit:
    move x:(r3+$1f),a
    tst a
    bne level
    move x:(r3+$a),a
    tst a
    beq level               ;       the recording is at its end
    sub #<$1,a
    move a1,x:(r3+$a)
    move x:(r3+$9),a
    move a1,r1
    move x:(r3+$2b),a       ;       the samples a word
    move y:(r1)+,x0
    move x0,x:(r3+$20)
    move r1,b
    move x:(r3+$2c),x0      ;       past the stored words: back by the loop's
    cmp x0,b
    move x:(r3+$2d),x0
    sub x0,b ifeq
    move a1,x:(r3+$1f)
    move b1,x:(r3+$9)
    bra join
level:
    move x:(r2)+,a
    tst a
    beq smooth
    move x:(r3+$b),a
    clr a a1,r1
    move a,x:(r3+$1a)
    move y:(r1)+,x0
    move r1,b
    move x0,x:(r3+$1b)
    move b1,x:(r3+$b)
    bra join
smooth:
    move x:(r2)+,a
    move x:(r3+$22),b
    sub b,a x:(r2)+,y0
    asr #$9,a,a
    add a,b
    move x:(r3+$23),x0
    tfr x0,a
    mac -y0,x0,a
    move b,x:(r3+$22)
    move a,x:(r3+$23)
    bra join
; --- the recording a strike picked: its samples, its levels, its rate by Tune, its loop
load:
    clr b a1,r2
    move r4,a
    move b,x:(r3+$18)
    move x:(r2)+,x0         ;       where its samples are, from r4
    add x0,a
    move a1,x:(r3+$9)
    move x:(r2)+,x0         ;       how many words it plays
    move x0,x:(r3+$a)
    move r4,a
    move x:(r2)+,x0         ;       where its levels are
    add x0,a x:(r2)+,y0     ;       its rate
    move x:(r3+$4),x0
    mpy y0,x0,a a1,r1
    asl #$2,a,a
    move #$3f,x0            ;       at most 0.49: a sample a turn
    cmp x0,a
    tgt x0,a
    move a,x:(r3+$1d)
    move x0,x:(r3+$1e)         ;       the first sample at the next turn
    move y:(r1)+,x0         ;       the first level, at once
    move x0,x:(r3+$22)
    move r1,a
    move x0,x:(r3+$1b)
    move a1,x:(r3+$b)
    move r4,a
    move x:(r2)+,x0         ;       where its stored words end
    add x0,a
    move a1,x:(r3+$2c)
    move x:(r2)+,x0         ;       its loop's words
    move x0,x:(r3+$2d)
    move x:(r3+$7),x0
    move x0,x:(r3+$21)
    clr a
    move a,x:(r3+$1a)
    bra join
; === E: the phase, and a sample when it passes half
turne:
    lua (r3+$1d),r2
    move x:(r2)+,x0
    move x:(r2),a
    add x0,a #$40,y0
    cmp y0,a
    sub y0,a ifge
    move a,x:(r2)+
    blt join                ;       no new sample yet
    move x:(r2),a
    tst a
    beq stop                ;       no sample: the end, or a turn before the first word
    sub #<$1,a
    move x:(r3+$28),x0
    move a1,x:(r2)+
    move x:(r2),b            ;       the sample: the word's top bits, plus half a step
    tfr b,a
    and x0,a
    move x:(r3+$29),x0
    add x0,a
    move x:(r3+$2a),x0
    asl x0,b,b
    move a,x1               ;       x1 = (c + 0.5) / 2^(b - 1)
    move b1,x:(r2)+           ;       and the word moves up
    move x:(r2),a          ;       a level every 256 samples: turn T fetches it
    sub #<$1,a
    bgt lkeep
    move x:(r3+$1),x0
    move x0,x:(r3+$1a)
    move x:(r3+$7),a
lkeep:
    move a1,x:(r2)+
    move x:(r2)+,y0          ;       the pulse: the sample by the level, the envelope and Level
    mpy x1,y0,a x:(r2)+,y0
    move a,x0
    mpy y0,x0,a x:(r2)+,y0
    move a,x0
    mpy y0,x0,a x:(r2)+,x0
    move a,x:(r2)+
    move x0,x:(r2)+
    bra join
stop:
    clr a
    move a,x:(r3+$26)
    move a,x:(r3+$27)
    bra join
; --- T's strike: the envelope at 0.6 + 0.4 accent; what was playing stops
strike:
    move x:$0,x0            ; @in1  Accent, as it is now
    tfr x0,b
    tst b
    clr b iflt
    asl #$2,b,b             ;       a full control level (1/4) is 1
    move x:(r3+$1),x0
    cmp x0,b
    tgt x0,b                ;       at most 1
    move x:(r3+$2),y0             ;       the knob: what an accented strike adds
    move b,x0
    mpy y0,x0,b
    move x:(r3+$3),y0           ;       the plain strike
    add y0,b
    move x:$0,x0            ; @in2  Open
    move b,x:(r3+$23)
    tfr x0,a
    lua (r3+$c),r2          ;       the closed recording
    move x:(r3+$5),x0
    tst a
    ble sset
    lua (r3+$12),r2          ;       the open one if the Open input is high
    move x:(r3+$6),x0
sset:
    move r2,a
    move x0,x:(r3+$1c)
    move a1,x:(r3+$18)
    clr a
    move a,x:(r3+$a)
    move a,x:(r3+$1f)
join:
; --- every sample: the pulse while its count lasts; r4 past the Y words, r3 past the X words
    move x:(r3+$26),b
    move x:(r3+$27),a
    sub #<$1,a
    clr a iflt
    clr b iflt
    move a1,x:(r3+$27)
    move r4,a
    move x:(r3+$8),x0
    add x0,a
    lua (r3+$2e),r3
    move a1,r4
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
