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
; 64 apart, so a reader never meets the line's end); three readers (horn left, horn right, drum),
; each at a delay that follows its goal, between two samples; each by its level; left is the
; horn's left and the drum, right the horn's right and the drum.
; One slow job a sample, eight a round (12,000 rounds a second): the horn's speed (towards
; stop, slow or fast by Speed, or fast while Fast is high; Accel says how quickly), its place
; and sine, its cosine, its two levels (1 less the tremolo's half, more or less the cosine's
; share), its two delays (half the line, more or less the sine by Doppler); the drum's speed,
; place and delay, and level. A job leaves the next one's distance from the branch in JN.
; The three levels glide: each round a level moves 1/32 of the way to what its job worked out
; (2.7 ms), the horn's two in the jobs of its cosine and its delays, the drum's in its own; so a
; step of Horn, Drum or Tremolo is no step in the sound (a click a step, heard on the Key).
; X data (41 words, then the two lines, 128 words each):
; [0] the next slow job, as its distance, [1] the horn's speed to go to (Speed), [2] the drum's,
; [3] the horn's speed when fast, [4] the drum's, [5] Rate, halved,
; [6] how fast a rotor comes to its speed (Accel), [7] the Fast input, as it was read,
; [8] the horn's speed, [9] the horn's place, -1..1 a turn, [10] its sine, [11] its cosine,
; [12] the drum's speed, [13] the drum's place, [14] how far the horn's delay swings (Doppler),
; [15] the drum's, [16] 1 less half the horn's tremolo (Tremolo), [17] half the horn's tremolo,
; [18] the same two, [19] for the drum, [20] Horn, [21] Drum,
; [22] where the horn's line is written now, [23] the drum's, [24] the words of all this data,
; [25] the split at 800 Hz, [26] what is under it, [27] where the lines are written, 0..63,
; [28] the horn's line's place in this data, [29] the drum's delay to go to,
; [30] the drum's delay, of 64 samples, [31] the drum's level now, [32] the drum, now,
; [33] the horn's delay to go to, left,, [34] its delay,, [35] its level now,
; [36] the same three, [37] for the, [38] right, [39] the horn's level to go to, left,
; [40] and right.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

    move x:(r3),x0            ;       which slow job
    tfr x0,a
    lsr #$10,a
    move a1,r1
jump:
    bra r1                  ;       @to speedh sinh cosh gainsh delaysh speedd sind cosd
; --- the horn's speed
speedh:
    move x:$0,a             ; @in0  Fast
    move a,x:(r3+$7)
    move x:(r3+$1),b
    move x:(r3+$3),y1
    tst a
    tgt y1,b                ;       Fast is high: fast, whatever Speed says
    move b,x0
    move x:(r3+$5),y0
    mpy y0,x0,a
    asl a                   ;       the speed to go to
    move x:(r3+$8),x0
    sub x0,a
    move a,x1
    move x:(r3+$6),y0
    mpy x1,y0,a
    add x0,a
    move a,x:(r3+$8)
    move #$15,x1
    move x1,x:(r3)
    bra audio
; --- its place, and its sine
sinh:
    move x:(r3+$8),a
    asr #$9,a,a
    move x:(r3+$9),x0
    add x0,a
    move a1,x:(r3+$9)
    move a1,x1
    tfr x1,a
    abs a
    move a,y0
    tfr x1,a
    mac -x1,y0,a
    asl #$2,a,a             ;       4 p (1 - |p|): a sine, near enough for a rotor
    move a,x:(r3+$a)
    move #$25,x1
    move x1,x:(r3)
    bra audio
cosh:
    move x:(r3+$9),a
    move #$40,x0
    add x0,a                ;       a quarter turn on
    move a1,x1
    tfr x1,a
    abs a
    move a,y0
    tfr x1,a
    mac -x1,y0,a
    asl #$2,a,a             ;       4 p (1 - |p|): a sine, near enough for a rotor
    move a,x:(r3+$b)
    move x:(r3+$27),a       ;       the horn's level, left, glides
    move x:(r3+$23),x0
    sub x0,a
    asr #$5,a,a
    add x0,a
    move a,x:(r3+$23)
    move #$39,x1
    move x1,x:(r3)
    bra audio
; --- its levels: left 1 - t/2 + t/2 cos, right 1 - t/2 - t/2 cos, by Horn
gainsh:
    move x:(r3+$b),x0
    move x:(r3+$11),y0
    mpy y0,x0,a
    move a,x1
    move x:(r3+$10),b
    tfr b,a
    add x1,a
    sub x1,b
    move a,x0
    move x:(r3+$14),y0
    mpy y0,x0,a
    move a,x:(r3+$27)       ;       where the left level is to go
    move b,x0
    mpy y0,x0,a
    move a,x:(r3+$28)       ;       and the right
    move #$4b,x1
    move x1,x:(r3)
    bra audio
; --- its delays: half the line, more or less the sine by Doppler
delaysh:
    move x:(r3+$a),x0
    move x:(r3+$e),y0
    mpy y0,x0,a
    move #$40,x1
    tfr x1,b
    sub a,b
    add x1,a
    move a,x:(r3+$21)
    move b,x:(r3+$24)
    move x:(r3+$28),a       ;       the horn's level, right, glides
    move x:(r3+$26),x0
    sub x0,a
    asr #$5,a,a
    add x0,a
    move a,x:(r3+$26)
    move #$5d,x1
    move x1,x:(r3)
    bra audio
; --- the drum's speed
speedd:
    move x:(r3+$7),a
    move x:(r3+$2),b
    move x:(r3+$4),y1
    tst a
    tgt y1,b                ;       Fast is high: fast, whatever Speed says
    move b,x0
    move x:(r3+$5),y0
    mpy y0,x0,a
    asl a                   ;       the speed to go to
    move x:(r3+$c),x0
    sub x0,a
    move a,x1
    move x:(r3+$6),y0
    mpy x1,y0,a
    asr #$2,a,a             ;       the drum is four times as heavy
    add x0,a
    move a,x:(r3+$c)
    move #$71,x1
    move x1,x:(r3)
    bra audio
; --- its place, its sine and its delay
sind:
    move x:(r3+$c),a
    asr #$9,a,a
    move x:(r3+$d),x0
    add x0,a
    move a1,x:(r3+$d)
    move a1,x1
    tfr x1,a
    abs a
    move a,y0
    tfr x1,a
    mac -x1,y0,a
    asl #$2,a,a             ;       4 p (1 - |p|): a sine, near enough for a rotor
    move a,x0
    move x:(r3+$f),y0
    mpy y0,x0,a
    move #$40,x1
    add x1,a
    move a,x:(r3+$1d)
    move #$86,x1
    move x1,x:(r3)
    bra audio
; --- its cosine and its level
cosd:
    move x:(r3+$d),a
    move #$40,x0
    add x0,a
    move a1,x1
    tfr x1,a
    abs a
    tfr x1,a a,y0
    mac -x1,y0,a
    asl #$2,a,a             ;       4 p (1 - |p|): a sine, near enough for a rotor
    move a,x0
    move x:(r3+$13),y0
    move x:(r3+$12),a
    mac y0,x0,a
    move a,x0
    move x:(r3+$15),y0
    mpy y0,x0,a
    move x:(r3+$1f),x0      ;       the drum's level glides
    sub x0,a
    asr #$5,a,a
    add x0,a
    move a,x:(r3+$1f)
    move #$1,x1
    move x1,x:(r3)
; === every sample
audio:
    move x:$0,x0            ; @in1  In
    lua (r3+$19),r2
    move x:(r2)+,y1
    move x:(r2),a            ;       the split: what is under 800 Hz, and the rest
    tfr x0,b
    sub a,b
    move b,y0
    mac y1,y0,a
    move a,x:(r2)+ a,y0       ;       y0 = the drum's part
    tfr x0,b
    sub y0,b
    move b,x1               ;       x1 = the horn's
; --- the lines: written one place back a sample, and again 64 on
    move x:(r2),a
    sub #<$1,a
    and #<$3f,a
    move a1,x:(r2)+
    move r3,b
    add a,b
    move x:(r2)+,x0
    add x0,b
    move b1,r1
    move b1,x:(r3+$16)
    move x1,x:(r1)
    add #<$20,b
    add #<$20,b
    move b1,r1
    move x1,x:(r1)
    add #<$20,b
    add #<$20,b
    move b1,r1
    move b1,x:(r3+$17)
    move y0,x:(r1)
    add #<$20,b
    add #<$20,b
    move b1,r1
    move y0,x:(r1)
; --- the drum
    move x:(r2)+,a
    move x:(r2),x0
    sub x0,a
    asr #$3,a,a
    add x0,a                ;       the delay follows where it is to go
    move a,x:(r2)+ a,y0
    lsr #$11,a              ;       its whole samples
    move x:(r3+$17),x0
    add x0,a
    move a1,r1
    tfr y0,a
    lsl #$7,a
    lsr a
    move a1,y0              ;       y0 = the part of a sample
    move x:(r1)+,x0
    move x:(r1),a
    sub x0,a
    move a,y1
    mpy y1,y0,a
    add x0,a                ;       between the two samples
    move a,x0
    move x:(r2)+,y0
    mpy y0,x0,b
    move b,x:(r2)+
; --- the horn, left
    move x:(r2)+,a
    move x:(r2),x0
    sub x0,a
    asr #$3,a,a
    add x0,a                ;       the delay follows where it is to go
    move a,x:(r2)+ a,y0
    lsr #$11,a              ;       its whole samples
    move x:(r3+$16),x0
    add x0,a
    move a1,r1
    tfr y0,a
    lsl #$7,a
    lsr a
    move a1,y0              ;       y0 = the part of a sample
    move x:(r1)+,x0
    move x:(r1),a
    sub x0,a
    move a,y1
    mpy y1,y0,a
    add x0,a                ;       between the two samples
    move a,x0
    move x:(r2)+,y0
    mac y0,x0,b
    move b,x:$0             ; @out0 Left
; --- the horn, right
    move x:(r2)+,a
    move x:(r2),x0
    sub x0,a
    asr #$3,a,a
    add x0,a                ;       the delay follows where it is to go
    move a,x:(r2)+ a,y0
    lsr #$11,a              ;       its whole samples
    move x:(r3+$16),x0
    add x0,a
    move a1,r1
    tfr y0,a
    lsl #$7,a
    lsr a
    move a1,y0              ;       y0 = the part of a sample
    move x:(r1)+,x0
    move x:(r1),a
    sub x0,a
    move a,y1
    mpy y1,y0,a
    add x0,a                ;       between the two samples
    move a,x0
    move x:(r2)+,y0
    move x:(r3+$20),b
    mac y0,x0,b
    move r3,a
    move x:(r3+$18),x0
    add x0,a
    move a1,r3
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out1 Right
