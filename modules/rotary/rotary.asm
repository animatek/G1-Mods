; Rotary (G1-Mods, frame8's variant 31): a rotary speaker. The sound is split at 800 Hz into
; a horn and a drum that turn at their own speeds; each is heard through a delay that swings
; with its turning (the pitch rises as it comes, falls as it goes) and a level that does (louder
; as it faces). The horn is heard from two sides, left and right; the drum from one. The speeds
; and depths are those of the rotary in Felucca-Engines' WHEEL (Leo Kuroshita, Hügelton
; Instruments; MIT), which has no delay line: here it is an effect of its own, after the voices.
;   inputs 0 Fast, 1 In        outputs 0 Left, 1 Right
;   parameters 0 Speed (0 stop, 1 slow, 2 fast), 1 Rate, 2 Accel, 3 Doppler, 4 Tremolo, 5 Horn,
;              6 Drum
; Every sample: In is split (one pole), each half written into its line of 64 samples (twice,
; 64 apart, so a reader never meets the line's end); three readers (the drum, the horn's left,
; the horn's right), each at a delay that follows its goal, between two samples; each by its
; level; left is the horn's left and the drum, right the horn's right and the drum.
; One slow job a sample, eight a round (12,000 rounds a second): the horn's speed (towards
; stop, slow or fast by Speed, or fast while Fast is high; Accel says how quickly), its place
; and sine, its cosine, its two levels (1 less the tremolo's half, more or less the cosine's
; share), its two delays (half the line, more or less the sine by Doppler); the drum's speed,
; place and delay, and level.
; The three levels glide: each round a level moves 1/32 of the way to what its job worked out
; (2.7 ms), the horn's two in the jobs of its cosine and its delays, the drum's in its own; so a
; step of Horn, Drum or Tremolo is no step in the sound (a click a step, heard on the Key).
;
; How it is laid out to be cheap (106 cycles on its dearest way, and none of them a wait of the
; DSP56300's pipeline; it was 209 with them: NOTES.md, "The Rotary at half its cycles"):
; - The order is: the split and the jump to the slow job (the head), the job, the readers. The
;   head's two chains take turns: one in a (the split), one in b (which job; where the lines are
;   written), so neither waits for a result it has just made.
; - Which job: X[JP] is the place of the job's own words in X. The head turns it into r2
;   (three instructions before r2 is used), takes two words there: the job's distance from the
;   jump (into r1, three instructions before `bra r1`) and the next job's place (kept in JP).
;   The job then reads its own words as x:(r2)+ in the order it meets them. The distances are
;   put into the X data by build.py from the marks @jump and @job0..7: no number typed here.
; - A word a job shares (with another job, or with the readers) is read by its distance from
;   r3, which stands at the readers' first word all through the job: x:(r3+$n), each with its
;   word's name in the comment as [=NAME] (build.py checks every one against its layout; after
;   the readers' first instruction, which each job carries in its last free line, r3 is one on:
;   [=NAME@1]).
; - A job keeps y0 (the drum's part) and y1 (the horn's): it works in a, b, x0 and x1.
; - The last job (the drum's cosine and level, the longest) runs into the readers; the others
;   jump there. Each job's last line before its store is the readers' first instruction.
; - The three delays are in Y: [0] where the lines are written (0..63, one back a sample), [1]
;   the drum's delay, [2] the left horn's, [3] the right's (of 64 samples: $400000 is 32). A
;   delay and where it is to go come in one move (x:(r2)+ and y:(r4)), and r4 ends past its Y
;   words by itself.
; - The two lines are in X, behind the words with names: the horn's 128 words, then the drum's.
;   (They were in Y for a day: a Reverb in the same patch has 1,295 of a DSP's 1,472 Y words in
;   its own lines, and the common area has to fit one DSP.) A line's sample is written at its
;   cell and 64 on. r1 is the horn's cell, r5 the drum's; the second writes are x:(r1+$3f) and
;   x:(r5+$3f), which leaves r1 one past the horn's cell: the horn's readers start from there
;   and read their later sample first (x:(r5)-).
; - A reader: its delay d glides (d += (goal - d) / 8); `mac d,#$11,acc` on an accumulator that
;   holds the line's cell leaves the reader's cell in its upper half and the part of a sample
;   in its lower (17 bits, at the top); the step between the two samples (limited) by that part
;   is an unsigned multiplication (mpysu: twice the product), halved, and the earlier sample
;   added. The three readers run in two chains, a and b, a reader's interpolation beside the
;   next one's glide.
; - The readers' X words are read through r2 from their third on: the lines' place is worked
;   out from r3 (an addition), and with it where this module's X words end, so r3 is there long
;   before the slot. The drum and the left horn between their samples wait in two X words (S3,
;   S1) and are read back at the end.
; Address registers: r1, r2 and r5, as Clavia's own audio modules use them (loaded and used
; inside one module, nothing kept from sample to sample); r3 and r4 are the chain's and end past
; this module's X and Y words; no n or m register, no r0, r6 or r7. Each is written three
; instructions or more before an address is made from it.
;
; X data (308 words: 52 with names, then the two lines): [0] KX the split at 800 Hz, [1] LO what is under it, [2] JP the slow job's
; words' place; the readers': [3] 128, [4] CEND how far it is from there past the X words, [5] TG3 the drum's delay to go to, [6] TG1 the
; left horn's, [7] TG2 the right's, [8] S3 the drum, [9] S1 the left horn, [10] G1 the left
; horn's level now, [11] G2 the right's; then for each job its distance from the
; jump, the next job's place and its own words:
; the horn's speed: TGH the speed Speed asks, FF the Fast input as it was read, FASTH the speed
; when fast, RATE Rate (halved), SPH the horn's speed, ACC how fast a rotor comes to its speed;
; its sine: PHH its place (-1..1 a turn), SH its sine; its cosine: GT1 the left level to go to,
; CH the cosine; its levels: TB half the horn's tremolo, TA 1 less that, LH Horn; its delays:
; AH how far the horn's delay swings (Doppler), GT2 the right level to go to; the drum's speed:
; TGD, FASTD, SPD as the horn's; its sine: PHD its place, AD its delay's swing; its cosine and
; level: TAD, TBD the drum's tremolo, LD Drum, G3 the drum's level now (the readers take it from there).
; Word 0 runs in the previous module's nop slot (no a or b, and no input: the module before
; may be the one that writes it); no branch lands on the nop slot or after it.

    move x:(r3+$2),y0        ;       which slow job: its words' place           [JP]
    move x:$0,x0             ; @in1  In
    tfr x0,a  r3,b           ;       a = In; b = this module's X words
    add y0,b  x:(r3)+,y1     ;       b = the job's words; y1 = the split        [KX]
    move x:(r3),x1           ;       x1 = what is under 800 Hz                  [LO]
    sub x1,a  b1,r2          ;       a = In less it; r2 = the job's words
    move y:(r4),b            ;       b = where the lines were written           [WI]
    tfr x1,a  a,y0           ;       y0 = In less it (limited)
    mac y1,y0,a              ;       a = what is under, a sample on
    add #<$3f,b              ;       one place back,
    tfr x0,a  a,x:(r3)+ a,y0 ;       kept; y0 = the drum's part; a = In         [LO]
    sub y0,a  x:(r2)+,r1     ;       a = the horn's; r1 = the job's distance
    and #<$3f,b              ;       of 64
    move x:(r2)+,x1  a,y1    ;       x1 = the next job's words' place; y1 = the horn's part (limited)
    move x1,x:(r3)+  b,y:(r4)     ;      both kept                                  [JP] [WI]
jump:
    bra r1                   ;       @jump @to speedh sinh cosh gainsh delaysh speedd sind cosd
; --- the horn's speed
speedh:
    move x:$0,x0             ; @in0 @job0 Fast
    tfr x0,a  x:(r2)+,b      ;       a = Fast; b = the speed Speed asks         [TGH]
    tst a  x0,x:(r2)+        ;       Fast kept for the drum                     [FF]
    move x:(r2)+,x0          ;       x0 = fast                                  [FASTH]
    tgt x0,b                 ;       Fast is high: fast, whatever Speed says
    move x:(r2)+,x1          ;       x1 = Rate, halved                          [RATE]
    move b,x0
    mpy x1,x0,a  x:(r2)+,b   ;       b = the horn's speed                       [SPH]
    subl b,a  x:(r2)-,x1     ;       a = the speed to go to, less the speed; x1 = Accel   [ACC]
    nop
    move a,x0
    mpy x1,x0,a
    add b,a
    move x:(r3)+,x1  y:(r4)+,b    ;       the readers begin: x1 = 128; b = where the lines are written; r4 = the delays   [C128] [WI]
    move a,x:(r2)            ;                                                  [SPH]
    bra readers
; --- its place, and its sine
sinh:
    move x:(r3+$f),x0        ; @job1 x0 = the horn's speed                      [=SPH]
    move x:(r2),a            ;       a = its place                              [PHH]
    mac x0,#$9,a             ;       a step on: the speed / 512
    nop
    move a1,x0               ;       x0 = the place, a step on (it wraps)
    tfr x0,b  a1,x:(r2)+     ;       kept                                       [PHH]
    abs b
    tfr x0,a
    move b,x1                ;       x1 = |p| (limited)
    mac -x1,x0,a             ;       p - p |p|
    asl #$2,a,a              ;       4 p (1 - |p|): a sine, near enough for a rotor
    move x:(r3)+,x1  y:(r4)+,b    ;       the readers begin: x1 = 128; b = where the lines are written; r4 = the delays   [C128] [WI]
    move a,x:(r2)            ;                                                  [SH]
    bra readers
; --- its cosine; the left level glides
cosh:
    move x:(r3+$13),a        ; @job2 a = the horn's place                       [=PHH]
    move #$40,x0
    add x0,a  x:(r2)+,b      ;       a quarter turn on; b = where the left level is to go   [GT1]
    move x:(r3+$7),x1        ;       x1 = the left level                        [=G1]
    sub x1,b  a1,x0          ;       x0 = p (it wraps)
    tfr x0,a
    abs a
    asr #$5,b,b
    add x1,b  a,x1           ;       b = the left level, a step on; x1 = |p| (limited)
    tfr x0,a
    move b,x:(r3+$7)         ;                                                  [=G1]
    mac -x1,x0,a
    asl #$2,a,a
    move x:(r3)+,x1  y:(r4)+,b    ;       the readers begin: x1 = 128; b = where the lines are written; r4 = the delays   [C128] [WI]
    move a,x:(r2)            ;                                                  [CH]
    bra readers
; --- its levels: left 1 - t/2 + t/2 cos, right 1 - t/2 - t/2 cos, by Horn
gainsh:
    move x:(r3+$18),x0       ; @job3 x0 = the cosine                            [=CH]
    move x:(r2)+,x1          ;       x1 = half the tremolo                      [TB]
    mpy x1,x0,a  x:(r2)+,b   ;       b = 1 less half the tremolo                [TA]
    move x:(r2)+,x1          ;       x1 = Horn                                  [LH]
    tfr b,a  a,x0            ;       x0 = the cosine's share (limited)
    add x0,a
    sub x0,b
    move a,x0                ;       x0 = left (limited)
    mpy x1,x0,a  b,x0        ;       a = left by Horn; x0 = right (limited)
    mpy x1,x0,b              ;       b = right by Horn
    move a,x:(r3+$17)        ;       where the left level is to go              [=GT1]
    move b,x:(r3+$21)        ;       and the right                              [=GT2]
    move x:(r3)+,x1  y:(r4)+,b    ;       the readers begin: x1 = 128; b = where the lines are written; r4 = the delays   [C128] [WI]
    bra readers
; --- its delays: half the line, more or less the sine by Doppler; the right level glides
delaysh:
    move x:(r3+$14),x0       ; @job4 x0 = the sine                              [=SH]
    move x:(r2)+,x1          ;       x1 = Doppler                               [AH]
    mpy x1,x0,a  #$40,b      ;       a = the swing; b = half the line
    sub a,b  #$40,x0         ;       b = half the line less the swing
    add x0,a                 ;       a = half the line and the swing
    move x:(r3+$8),x1        ;       x1 = the right level                       [=G2]
    move a,x:(r3+$3)         ;                                                  [=TG1]
    move x:(r2)+,a           ;       a = where the right level is to go         [GT2]
    sub x1,a
    move b,x:(r3+$4)         ;                                                  [=TG2]
    asr #$5,a,a
    add x1,a
    move x:(r3)+,x1  y:(r4)+,b    ;       the readers begin: x1 = 128; b = where the lines are written; r4 = the delays   [C128] [WI]
    move a,x:(r3+$7)         ;                                                  [=G2@1]
    bra readers
; --- the drum's speed
speedd:
    move x:(r3+$c),a         ; @job5 a = Fast, as the horn's job read it        [=FF]
    tst a  x:(r2)+,b         ;       b = the speed Speed asks                   [TGD]
    move x:(r2)+,x0          ;       x0 = fast                                  [FASTD]
    tgt x0,b                 ;       Fast is high: fast, whatever Speed says
    move x:(r3+$e),x1        ;       x1 = Rate, halved                          [=RATE]
    move b,x0
    mpy x1,x0,a  x:(r2),b    ;       b = the drum's speed                       [SPD]
    subl b,a                 ;       a = the speed to go to, less the speed
    move x:(r3+$10),x1       ;       x1 = Accel                                 [=ACC]
    move a,x0
    mpy x1,x0,a
    asr #$2,a,a              ;       the drum is four times as heavy
    add b,a
    move x:(r3)+,x1  y:(r4)+,b    ;       the readers begin: x1 = 128; b = where the lines are written; r4 = the delays   [C128] [WI]
    move a,x:(r2)            ;                                                  [SPD]
    bra readers
; --- its place, its sine and its delay
sind:
    move x:(r3+$26),x0       ; @job6 x0 = the drum's speed                      [=SPD]
    move x:(r2),a            ;       a = its place                              [PHD]
    mac x0,#$9,a             ;       a step on: the speed / 512
    nop
    move a1,x0               ;       x0 = the place, a step on (it wraps)
    tfr x0,a  a1,x:(r2)+     ;       kept                                       [PHD]
    abs a
    tfr x0,b
    move a,x1                ;       x1 = |p| (limited)
    mac -x1,x0,b  x:(r2)+,x1 ;       p - p |p|; x1 = the drum's Doppler         [AD]
    asl #$2,b,b              ;       4 p (1 - |p|)
    move #$40,a              ;       a = half the line
    move b,x0                ;       x0 = the sine (limited)
    mac x1,x0,a              ;       a = half the line and the swing
    move x:(r3)+,x1  y:(r4)+,b    ;       the readers begin: x1 = 128; b = where the lines are written; r4 = the delays   [C128] [WI]
    move a,x:(r3+$1)         ;                                                  [=TG3@1]
    bra readers
; --- its cosine and its level, which glides
cosd:
    move x:(r3+$29),a        ; @job7 a = the drum's place                       [=PHD]
    move #$40,x0
    add x0,a                 ;       a quarter turn on
    nop
    move a1,x0               ;       x0 = p (it wraps)
    tfr x0,a
    abs a
    tfr x0,b
    move a,x1                ;       x1 = |p| (limited)
    mac -x1,x0,b  x:(r2)+,a  ;       p - p |p|; a = 1 less half the drum's tremolo   [TAD]
    asl #$2,b,b              ;       the cosine
    move x:(r2)+,x1          ;       x1 = half the drum's tremolo               [TBD]
    move b,x0                ;       (limited)
    mac x1,x0,a  x:(r2)+,x1  ;       a = the drum's level; x1 = Drum            [LD]
    move x:(r2),b            ;       b = the drum's level now                   [G3]
    move a,x0                ;       (limited)
    mpy x1,x0,a              ;       a = where the drum's level is to go
    sub b,a
    asr #$5,a,a
    add b,a
    move x:(r3)+,x1  y:(r4)+,b    ;       the readers begin: x1 = 128; b = where the lines are written; r4 = the delays   [C128] [WI]
    move a,x:(r2)            ;                                                  [G3]
; === every sample: the lines, the three readers, the outputs
readers:
    move r3,x0               ; x0 = here (the readers' second X word)
    add x0,b  x:(r3)+,a      ; b = here and the lines' place; a = how far it is from here past the X words   [CEND]
    add #<$30,b              ; b = the horn's cell: the lines begin 48 words from here             [+LINES]
    add x0,a  r3,r2          ; a = past this module's X words; r2 = the readers' X words from here on
    add x1,b  b1,r1          ; b = the drum's cell; r1 = the horn's
    move a1,r3               ; r3 = past this module's X words
    move b1,r5               ; r5 = the drum's cell
    move x:(r2)+,a           ; a = the drum's delay to go to                                  [TG3]
    move y1,x:(r1)+          ; the horn's part into its line; r1 = its readers' place, one on
    move y1,x:(r1+$3f)       ; and 64 on
    move y:(r4),y1           ; y1 = the drum's delay                                          [D3]
    sub y1,a  y0,x:(r5)+     ; the drum's part into its line
    asr #$3,a,a
    add y1,a                 ; the delay follows where it is to go
    move y0,x:(r5+$3f)       ; and 64 on
    move a,x1  a,y:(r4)+     ; x1 = the delay; kept                                           [D3]
    mac x1,#$11,b            ; b1 = the drum reader's cell; b0 = the part of a sample
    move x:(r2)+,a  y:(r4),y1     ; a = the left horn's delay to go to; y1 = its delay             [TG1] [D1]
    sub y1,a  b1,r5          ; r5 = the drum's reader
    asr #$3,a,a
    add y1,a  b0,y0          ; y0 = the drum's part of a sample
    move r1,b                ; b = the horn readers' place
    move a,x1  a,y:(r4)+     ; x1 = the delay; kept                                           [D1]
    mac x1,#$11,b            ; b1 = the left reader's cell, one on; b0 = its part
    move x:(r5)+,x0          ; x0 = the drum's sample
    move x:(r5),a            ; a = the one after
    sub x0,a  b1,r5          ; r5 = the left reader
    move b0,y1               ; y1 = the left's part of a sample
    move a,x1                ; x1 = the step between the two (limited)
    mpysu x1,y0,a            ; twice the step by the part
    asr a  x:(r2)+,b  y:(r4),y0   ; b = the right horn's delay to go to; y0 = its delay            [TG2] [D2]
    add x0,a                 ; a = the drum between its two samples
    sub y0,b
    asr #$3,b,b
    add y0,b  a,x:(r2)+      ; the drum kept (limited)                                        [S3]
    move x:(r5)-,a           ; a = the left's later sample
    move b,x1  b,y:(r4)+     ; x1 = the delay; kept                                           [D2]
    move r1,b                ; b = the horn readers' place
    mac x1,#$11,b            ; b1 = the right reader's cell, one on; b0 = its part
    move x:(r5),x0           ; x0 = the left's sample
    sub x0,a  b1,r5          ; r5 = the right reader
    move b0,y0               ; y0 = the right's part of a sample
    move a,x1                ; x1 = the step (limited)
    mpysu x1,y1,a
    asr a  x:(r5)-,b         ; b = the right's later sample
    add x0,a  x:(r5),x0      ; a = the left horn between its two samples; x0 = the right's sample
    sub x0,b
    move a,x:(r2)-           ; the left kept (limited)                                        [S1]
    move b,x1                ; x1 = the step (limited)
    mpysu x1,y0,b
    asr b  x:(r2)+,x1        ; x1 = the drum                                                  [S3]
    add x0,b  x:(r2)+,x0     ; b = the right horn between its two samples; x0 = the left      [S1]
    move x:(r2+$29),y0       ; y0 = the drum's level (in its job's words)                     [=G3~G1]
    mpy x1,y0,a  b,y1        ; a = the drum by its level; y1 = the right (limited)
    mpy x1,y0,b  x:(r2)+,y0  ; b = the same; y0 = the left level                              [G1]
    mac y0,x0,b  x:(r2)+,y0  ; b = left; y0 = the right level                                 [G2]
    mpy y1,y0,a  a,x1        ; a = the right horn by its level; x1 = the drum as the right has it (limited)
    add x1,a  b,x:$0         ; @out0 Left
    nop                      ;       the next module's word 0 goes here
    move a,x:$0              ; @out1 Right
