; Monk (G1-Mods, frame8's variant 32): a voice that sings vowels. After MonkSynth's voice
; (Jonathan Taylor; MIT), which adds a grain of three damped formant sines and some breath at
; every period of the note; here each of them is a resonator that a strike at every period
; rings, which is the same thing, written new for this DSP.
;   inputs 0 Master, 1 Vowel        output 0 Out
;   parameters 0 Vowel, 1 Vowel CV, 2 Head, 3 Breath, 4 Pitch, 5 Fine, 6 Level
; Every sample: a count of samples down to the next strike (the note's period is a whole number
; of samples, so the pitch goes in steps, as MonkSynth's does, and nothing folds); five
; resonators, y = 2 (r cos w) y' - r^2 y'' + strike: the three formants, and two at 4950 and 3802
; Hz for the breath, whose strike is Breath's size; their sum through a high-pass at 5 Hz, and
; Level.
; One slow job a sample, eight a round: the period from Master by Pitch and Fine (1 / the step
; by Newton's rule, no division); the vowel from its knob and input, smoothed, as a place in the
; tables; each formant's angle from its table (33 points along the five vowels oo, oh, ah, eh,
; ee, a Catmull-Rom curve through MonkSynth's) by Head, and what a strike gives it; each
; formant's feedback from its angle. A job leaves the next one's distance from the branch in JN.
; X data (55 words, then the three tables of 33):
; [0] the next slow job, as its distance, [1] Pitch's ratio, [2] Fine's, halved,
; [3] 1 / the note's step, / 4096, [4] 1, [5] Vowel, [6] how much the Vowel input moves it,
; [7] the vowel, 0..1, smoothed, [8] its place in the vowels' tables, [9] and how far past it,
; [10] Head: 0.75 to 1.25, halved, [11] where the first formant's table is in this data,
; [12] the second's, [13] the third's, [14] the first formant's angle a sample, times 4,
; [15] the second's, [16] the third's, [17] the first formant's loss a sample, [18] the second's,
; [19] the third's, [20] 1 / 6144, [21] a strike's size, / 4, [22] the words of all this data,
; [23] the note's period in samples, [24] the samples to the next strike, [25] a strike,
; [26] the first formant: what a strike gives it,, [27] half its feedback from its last value,,
; [28] its last value,, [29] its feedback from the one before,, [30] the one before,
; [31] the second: what a strike gives it,, [32] half its feedback from its last value,,
; [33] its last value,, [34] its feedback from the one before,, [35] the one before,
; [36] the third: what a strike gives it,, [37] half its feedback from its last value,,
; [38] its last value,, [39] its feedback from the one before,, [40] the one before,
; [41] the breath's first: what a strike gives it,, [42] half its feedback from its last value,,
; [43] its last value,, [44] its feedback from the one before,, [45] the one before,
; [46] the breath's second: what a strike gives it,, [47] half its feedback from its last value,,
; [48] its last value,, [49] its feedback from the one before,, [50] the one before,
; [51] the five, last sample, [52] 0.9997, [53] the output before Level, last sample, [54] Level.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 152 -> 135 cycles on the chip's dearest way (134 ->
; 125 as G1-Emu counts). A comment's part about a word that moved may stand a line off. The distance to the next
; turn's code, which was a number, is written as its labels, #(there-here): the assembler counts it.

    move x:(r3),x0            ;       which slow job
    tfr x0,a
    lsr #$10,a
    move a1,r1
jump:
    bra r1                  ;       @to pitch vowel form1 form2 form3 cos1 cos2 cos3
; --- the note's period: q = 1 / (4096 step), q <- 2 q (1 - 4096 step q / 2); a q that is too
;     large by half again is halved instead
pitch:
    move x:$0,x0            ; @in0  Master: the master's step
    move x:(r3+$1),y0
    mpy y0,x0,a
    asl #$6,a,a
    move x:(r3+$2),y0
    move a,x0
    mpy y0,x0,a
    asl a
    move x:(r3+$3),y0
    move a,x0               ;       x0 = the note's step: 2 f / 96000
    mpy y0,x0,a #$60,x1
    asl #$b,a,a             ;       4096 step q / 2: a half when q is right
    cmp x1,a
    bge halve
    move x:(r3+$4),b
    sub a,b
    move b,x1
    mpy x1,y0,a
    asl a
    bra newq
halve:
    tfr y0,a
    asr a
newq:
    move a,x:(r3+$3)
    lsr #$a,a               ;       2 / step: the period in samples
    move #(vowel-jump),x1 
    move a1,x:(r3+$17)
    move x1,x:(r3)
    bra audio
; --- the vowel: the knob and the input by its amount, held to 0..1, smoothed; its place in the tables
vowel:
    move x:$0,x0            ; @in1  Vowel
    move x:(r3+$6),y0
    mpy y0,x0,a
    asl #$2,a,a
    move x:(r3+$5),x0
    add x0,a #$7f,x0
    cmp x0,a
    tgt x0,a
    tst a
    clr a iflt
    move x:(r3+$7),x0
    sub x0,a
    asr #$4,a,a
    add x0,a
    tfr a,b
    move a,x:(r3+$7)
    lsr #$12,a              ;       32 steps along the tables
    move #(form1-jump),x1 
    move a1,x:(r3+$8)
    tfr b,a
    lsl #$6,a
    lsr a
    move x1,x:(r3)
    move a1,x:(r3+$9)
    bra audio
form1:
    move r3,b
    move x:(r3+$8),x0
    add x0,b
    move x:(r3+$b),x0
    add x0,b
    move b1,r1
    move x:(r3+$9),y0
    move x:(r1)+,x0         ;       the table's two values round the vowel
    move x:(r1),a
    sub x0,a #(form2-jump),x1
    move x1,x:(r3)
    move a,x1
    mpy x1,y0,a
    add x0,a
    move x:(r3+$a),y0
    move a,x0
    mpy y0,x0,a
    asl a                   ;       by Head: the formant's angle, times 4
    move x:(r3+$15),y0
    move a,x:(r3+$e)
    move a,x0
    mpy y0,x0,a             ;       a strike rings it as a sine from zero: the sine of the angle, near the angle
    move a,x:(r3+$1a)
    bra audio
form2:
    move r3,b
    move x:(r3+$8),x0
    add x0,b
    move x:(r3+$c),x0
    add x0,b
    move b1,r1
    move x:(r3+$9),y0
    move x:(r1)+,x0         ;       the table's two values round the vowel
    move x:(r1),a
    sub x0,a #(form3-jump),x1
    move x1,x:(r3)
    move a,x1
    mpy x1,y0,a
    add x0,a
    move x:(r3+$a),y0
    move a,x0
    mpy y0,x0,a
    asl a                   ;       by Head: the formant's angle, times 4
    move x:(r3+$15),y0
    move a,x:(r3+$f)
    move a,x0
    mpy y0,x0,a             ;       a strike rings it as a sine from zero: the sine of the angle, near the angle
    move a,x:(r3+$1f)
    bra audio
form3:
    move r3,b
    move x:(r3+$8),x0
    add x0,b
    move x:(r3+$d),x0
    add x0,b
    move b1,r1
    move x:(r3+$9),y0
    move x:(r1)+,x0         ;       the table's two values round the vowel
    move x:(r1),a
    sub x0,a #(cos1-jump),x1
    move x1,x:(r3)
    move a,x1
    mpy x1,y0,a
    add x0,a
    move x:(r3+$a),y0
    move a,x0
    mpy y0,x0,a
    asl a                   ;       by Head: the formant's angle, times 4
    move x:(r3+$15),y0
    move a,x:(r3+$10)
    move a,x0
    mpy y0,x0,a             ;       a strike rings it as a sine from zero: the sine of the angle, near the angle
    move a,x:(r3+$24)
    bra audio
cos1:
    move x:(r3+$e),y0
    mpy y0,y0,a             ;       u = (4 angle)^2; cos = 1 - u / 32 + u^2 / 6144
    move x:(r3+$4),b
    move a,y0
    mpy y0,y0,a
    move x:(r3+$14),x0
    tfr y0,a a,x1
    asr #$5,a,a
    sub a,b
    mac x1,x0,b
    move x:(r3+$11),y0
    move b,x0
    mpy y0,x0,a             ;       by the formant's loss: half its feedback
    move #(cos2-jump),x1 
    move a,x:(r3+$1b)
    move x1,x:(r3)
    bra audio
cos2:
    move x:(r3+$f),y0
    mpy y0,y0,a             ;       u = (4 angle)^2; cos = 1 - u / 32 + u^2 / 6144
    move x:(r3+$4),b
    move a,y0
    mpy y0,y0,a
    move x:(r3+$14),x0
    tfr y0,a a,x1
    asr #$5,a,a
    sub a,b
    mac x1,x0,b
    move x:(r3+$12),y0
    move b,x0
    mpy y0,x0,a             ;       by the formant's loss: half its feedback
    move #(cos3-jump),x1 
    move a,x:(r3+$20)
    move x1,x:(r3)
    bra audio
cos3:
    move x:(r3+$10),y0
    mpy y0,y0,a             ;       u = (4 angle)^2; cos = 1 - u / 32 + u^2 / 6144
    move x:(r3+$4),b
    move a,y0
    mpy y0,y0,a
    move x:(r3+$14),x0
    tfr y0,a a,x1
    asr #$5,a,a
    sub a,b
    mac x1,x0,b
    move x:(r3+$13),y0
    move b,x0
    mpy y0,x0,a             ;       by the formant's loss: half its feedback
    move #(pitch-jump),x1 
    move a,x:(r3+$25)
    move x1,x:(r3)
; === every sample
audio:
    lua (r3+$17),r2
    clr b x:(r2)+,x0
    move x:(r2),a
    sub #<$1,a
    add x0,a ifle           ;       the period's end: a strike
    move a1,x:(r2)+
    move x:(r2)+,y0
    tle y0,b
    move x:(r2)+,x0 b,y1    ;       y1 = the strike, or nothing; the first formant
    mpy x0,y1,a x:(r2)+,x0
    move x:(r2)+,y0
    mac y0,x0,a
    mac y0,x0,a x:(r2)+,x0
    move x:(r2),x1
    mac -x1,x0,a
    move y0,x:(r2)+
    move a,x:(r3+$1c)
    tfr a,b x:(r2)+,x0      ;       the second
    mpy x0,y1,a x:(r2)+,x0
    move x:(r2)+,y0
    mac y0,x0,a
    mac y0,x0,a x:(r2)+,x0
    move x:(r2),x1
    mac -x1,x0,a
    move y0,x:(r2)+
    move a,x:(r3+$21)
    add a,b x:(r2)+,x0      ;       the third
    mpy x0,y1,a x:(r2)+,x0
    move x:(r2)+,y0
    mac y0,x0,a
    mac y0,x0,a x:(r2)+,x0
    move x:(r2),x1
    mac -x1,x0,a
    move y0,x:(r2)+
    move a,x:(r3+$26)
    add a,b x:(r2)+,x0      ;       the breath's first
    mpy x0,y1,a x:(r2)+,x0
    move x:(r2)+,y0
    mac y0,x0,a
    mac y0,x0,a x:(r2)+,x0
    move x:(r2),x1
    mac -x1,x0,a
    move y0,x:(r2)+
    move a,x:(r3+$2b)
    add a,b x:(r2)+,x0      ;       the breath's second
    mpy x0,y1,a x:(r2)+,x0
    move x:(r2)+,y0
    mac y0,x0,a
    mac y0,x0,a x:(r2)+,x0
    move x:(r2),x1
    mac -x1,x0,a
    move y0,x:(r2)+
    move a,x:(r3+$30)
    add a,b
; --- a high-pass at 5 Hz, Level
    move x:(r2),x0
    move b,x:(r2)+
    sub x0,b x:(r2)+,y0
    move x:(r2),x0
    mac y0,x0,b r3,a
    move x:(r3+$16),x0
    add x0,a b,x:(r2)+
    move b,x0
    move a1,r3
    move x:(r2)+,y0
    mpy y0,x0,b
    asl b
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
