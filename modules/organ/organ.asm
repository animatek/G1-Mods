; Organ (G1-Mods, frame16's variant 2): a tonewheel organ's voice, nine sine partials at the
; drawbars' footages, a percussion and a key click. After the WHEEL engine of Felucca-Engines
; (Leo Kuroshita, Hügelton Instruments; MIT), written new for this DSP; no rotary and no drive
; here (they belong after the voices are mixed).
;   inputs 0 Master, 1 Gate        output 0 Out
;   parameters 0..8 the drawbars 16' 5 1/3' 8' 4' 2 2/3' 2' 1 3/5' 1 1/3' 1' (0..8), 9 Perc,
;              10 Click, 11 Pitch, 12 Fine, 13 Level
; A partial is a phase that runs on for ever (a key finds the wheels where they are), the sine
; of it as a parabola set right (q = p (1 - |p|), then q (0.775 + 0.9 |q|) 4), and its level,
; which a drawbar's routine writes as the two words the sine's two parts take. The partials are
; 0.5, 1.5, 1, 2, 3, 4, 5, 6 and 8 times the note; one above 6 kHz is an octave lower, as the top
; of a tonewheel set is.
; Four turns take the samples in fours, so a partial is worked out 24,000 times a second:
;   A, B, C  three partials each
;   D  the click's noise; the nine and the click, by the gate (1.3 ms up, 5 ms down) and Level,
;      as the output, held for four samples; and one slow job
; The slow jobs, one each time D comes, eighteen a round (1,333 rounds a second): the note from
; Master by Pitch and Fine; each partial's step; the gate and its last change, whose rise
; strikes the percussion and the click (its fall the click, half as loud); the percussion's and
; the click's decay; the click's level; the percussion on the 4' and the 2 2/3' partials, added
; to their drawbars' levels. A job leaves the next one's distance from the branch in JN.
; X data (65 words):
; [0] whose turn it is, [1] the 1 3/5' partial: its step,, [2] its phase,, [3] its two,
; [4] levels, [5] the 1 1/3' partial: its step,, [6] its phase,, [7] its two, [8] levels,
; [9] the 1' partial: its step,, [10] its phase,, [11] its two, [12] levels,
; [13] the 16' partial: its step,, [14] its phase,,
; [15] what its level takes of the sine's square part,, [16] and of its straight part,
; [17] the 5 1/3' partial: its step,, [18] its phase,, [19] its two, [20] levels,
; [21] the 8' partial: its step,, [22] its phase,, [23] its two, [24] levels,
; [25] the 4' partial: its step,, [26] its phase,, [27] its two, [28] levels,
; [29] the 2 2/3' partial: its step,, [30] its phase,, [31] its two, [32] levels,
; [33] the 2' partial: its step,, [34] its phase,, [35] its two, [36] levels,
; [37] the output, held, [38] the next slow job, as its distance, [39] the note: 8 f / 96000,
; [40] Pitch's ratio, [41] Fine's, halved, [42] the gate's last change: 1 up, -1/2 down,
; [43] the percussion's envelope, [44] its decay a round (Perc), [45] the click's envelope,
; [46] Click, [47] the 4' drawbar's two levels,
; [48] (the partial's own have the percussion added), [49] the 2 2/3' drawbar's, [50] two,
; [51] the percussion's two levels on the 4' (Perc), [52] (none: 0), [53] and on the,
; [54] 2 2/3', [55] the words of all this data, [56] $0343fd: the noise's multiplier,
; [57] the noise's state, [58] the click's level now, [59] turn A's partials, [60] turn B's,
; [61] turn C's, [62] the gate: 0 or 1, [63] the gate, smoothed, [64] Level.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 101 -> 99 cycles on the chip's dearest way (81 ->
; 79 as G1-Emu counts). A comment's part about a word that moved may stand a line off. The distance to the next turn's
; code, which was a number, is written as its labels, #(there-here): the assembler counts it.

    move x:(r3),x0            ;       whose turn it was
    tfr x0,a
    add #<$1,a
    and #<$3,a
    cmp #<$1,a
    move a1,x:(r3)
    blt turnd               ;       the dearest turn by the shortest way
    beq turna
    cmp #<$2,a
    beq turnb
; === C, A, B: three partials each
    lua (r3+$1),r2
    move x:(r2)+,x0
    move x:(r2),a           ;       the 1 3/5' partial
    add x0,a
    move a1,x1              ;       p, -1..1 a cycle, wrapped
    tfr x1,a x1,x:(r2)+
    abs a x:(r2)+,y1
    tfr x1,a a,y0
    mac -x1,y0,a            ;       q = p (1 - |p|): a quarter of the parabola
    abs a a,x0
    move a,y0
    mpy y1,y0,a x:(r2)+,y1
    add y1,a                ;       its level by (0.775 + 0.9 |q|) 4: the parabola made a sine
    move a,y0
    mpy y0,x0,b x:(r2)+,x0
    move x:(r2),a           ;       the 1 1/3' partial
    add x0,a
    move a1,x1              ;       p, -1..1 a cycle, wrapped
    tfr x1,a x1,x:(r2)+
    abs a x:(r2)+,y1
    tfr x1,a a,y0
    mac -x1,y0,a            ;       q = p (1 - |p|): a quarter of the parabola
    abs a a,x0
    move a,y0
    mpy y1,y0,a x:(r2)+,y1
    add y1,a                ;       its level by (0.775 + 0.9 |q|) 4: the parabola made a sine
    move a,y0
    mac y0,x0,b x:(r2)+,x0
    move x:(r2),a           ;       the 1' partial
    add x0,a
    move a1,x1              ;       p, -1..1 a cycle, wrapped
    tfr x1,a x1,x:(r2)+
    abs a x:(r2)+,y1
    tfr x1,a a,y0
    mac -x1,y0,a            ;       q = p (1 - |p|): a quarter of the parabola
    abs a a,x0
    move a,y0
    mpy y1,y0,a x:(r2)+,y1
    add y1,a                ;       its level by (0.775 + 0.9 |q|) 4: the parabola made a sine
    move a,y0
    mac y0,x0,b
    move b,x:(r3+$3d)
    bra join
turna:
    lua (r3+$d),r2
    move x:(r2)+,x0
    move x:(r2),a           ;       the 16' partial
    add x0,a
    move a1,x1              ;       p, -1..1 a cycle, wrapped
    tfr x1,a x1,x:(r2)+
    abs a x:(r2)+,y1
    tfr x1,a a,y0
    mac -x1,y0,a            ;       q = p (1 - |p|): a quarter of the parabola
    abs a a,x0
    move a,y0
    mpy y1,y0,a x:(r2)+,y1
    add y1,a                ;       its level by (0.775 + 0.9 |q|) 4: the parabola made a sine
    move a,y0
    mpy y0,x0,b x:(r2)+,x0
    move x:(r2),a           ;       the 5 1/3' partial
    add x0,a
    move a1,x1              ;       p, -1..1 a cycle, wrapped
    tfr x1,a x1,x:(r2)+
    abs a x:(r2)+,y1
    tfr x1,a a,y0
    mac -x1,y0,a            ;       q = p (1 - |p|): a quarter of the parabola
    abs a a,x0
    move a,y0
    mpy y1,y0,a x:(r2)+,y1
    add y1,a                ;       its level by (0.775 + 0.9 |q|) 4: the parabola made a sine
    move a,y0
    mac y0,x0,b x:(r2)+,x0
    move x:(r2),a           ;       the 8' partial
    add x0,a
    move a1,x1              ;       p, -1..1 a cycle, wrapped
    tfr x1,a x1,x:(r2)+
    abs a x:(r2)+,y1
    tfr x1,a a,y0
    mac -x1,y0,a            ;       q = p (1 - |p|): a quarter of the parabola
    abs a a,x0
    move a,y0
    mpy y1,y0,a x:(r2)+,y1
    add y1,a                ;       its level by (0.775 + 0.9 |q|) 4: the parabola made a sine
    move a,y0
    mac y0,x0,b
    move b,x:(r3+$3b)
    bra join
turnb:
    lua (r3+$19),r2
    move x:(r2)+,x0
    move x:(r2),a           ;       the 4' partial
    add x0,a
    move a1,x1              ;       p, -1..1 a cycle, wrapped
    tfr x1,a x1,x:(r2)+
    abs a x:(r2)+,y1
    tfr x1,a a,y0
    mac -x1,y0,a            ;       q = p (1 - |p|): a quarter of the parabola
    abs a a,x0
    move a,y0
    mpy y1,y0,a x:(r2)+,y1
    add y1,a                ;       its level by (0.775 + 0.9 |q|) 4: the parabola made a sine
    move a,y0
    mpy y0,x0,b x:(r2)+,x0
    move x:(r2),a           ;       the 2 2/3' partial
    add x0,a
    move a1,x1              ;       p, -1..1 a cycle, wrapped
    tfr x1,a x1,x:(r2)+
    abs a x:(r2)+,y1
    tfr x1,a a,y0
    mac -x1,y0,a            ;       q = p (1 - |p|): a quarter of the parabola
    abs a a,x0
    move a,y0
    mpy y1,y0,a x:(r2)+,y1
    add y1,a                ;       its level by (0.775 + 0.9 |q|) 4: the parabola made a sine
    move a,y0
    mac y0,x0,b x:(r2)+,x0
    move x:(r2),a           ;       the 2' partial
    add x0,a
    move a1,x1              ;       p, -1..1 a cycle, wrapped
    tfr x1,a x1,x:(r2)+
    abs a x:(r2)+,y1
    tfr x1,a a,y0
    mac -x1,y0,a            ;       q = p (1 - |p|): a quarter of the parabola
    abs a a,x0
    move a,y0
    mpy y1,y0,a x:(r2)+,y1
    add y1,a                ;       its level by (0.775 + 0.9 |q|) 4: the parabola made a sine
    move a,y0
    mac y0,x0,b
    move b,x:(r3+$3c)
    bra join
; === D: the click's noise; the nine and the click by the gate and Level; a slow job
turnd:
    lua (r3+$38),r2
    move x:(r2)+,y0         ;       x = x * $0343fd
    move x:(r2),x0
    mpy y0,x0,a
    asr a
    move a0,y1
    tfr y1,a a0,x:(r2)+
    sub x0,a                ;       the new less the last: the noise's top
    asr a
    move x:(r2)+,y0
    move a,x0
    mpy y0,x0,b x:(r2)+,x0    ;       b = the click
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,x0
    add x0,b x:(r2)+,a
    move x:(r2),x0
    sub x0,a
    asr #$5,a,a             ;       1.3 ms up,
    asr a iflt
    asr a iflt              ;       5 ms down
    add x0,a
    move b,x0
    move a,x:(r2)+ a,y0
    mpy y0,x0,a x:(r2)+,y0
    move a,x0
    mpy y0,x0,a
    move a,x:(r3+$25)
    move x:(r3+$26),a
    lsr #$10,a
    move a1,r2
jump:
    bra r2                  ;       @to note inc0 inc2 inc1 inc3 inc4 inc5 inc6 inc7 inc8 gate penv clke clkg percb3 perca3 percb4 perca4
; --- the note: Master by Pitch's ratio and Fine's
note:
    move x:$0,x0            ; @in0  Master: the master's step
    move x:(r3+$28),y0
    mpy y0,x0,a
    asl #$9,a,a
    move x:(r3+$29),y0
    move a,x0
    mpy y0,x0,a
    move #(inc0-jump),x1 
    move a,x:(r3+$27)
    move x1,x:(r3+$26)
    bra join
; --- the gate, 1 or 0, and its change: 1 up, -1/2 down, 0 none
gate:
    clr b x:$0,a            ; @in1  Gate
    tst a #$7f,x0
    tgt x0,b
    move x:(r3+$3e),a
    move b,x:(r3+$3e)
    sub a,b
    asr b iflt
    move #(penv-jump),x1 
    move b,x:(r3+$2a)
    move x1,x:(r3+$26)
    bra join
; --- the percussion's envelope: 1 at the gate's rise, and a step down
penv:
    move x:(r3+$2b),a
    move x:(r3+$2a),x0
    cmp x0,a
    tlt x0,a
    move x:(r3+$2c),y0
    move a,x0
    mac -y0,x0,a
    move #(clke-jump),x1 
    move a,x:(r3+$2b)
    move x1,x:(r3+$26)
    bra join
; --- the click's: 1 at the rise, 1/2 at the fall, and a step down (2.5 ms)
clke:
    move x:(r3+$2d),a
    move x:(r3+$2a),b
    abs b
    cmp b,a
    tlt b,a
    move #$26,y0
    move a,x0
    mac -y0,x0,a
    move #(clkg-jump),x1 
    move a,x:(r3+$2d)
    move x1,x:(r3+$26)
    bra join
clkg:
    move x:(r3+$2d),x0
    move x:(r3+$2e),y0
    mpy y0,x0,a
    move #(percb3-jump),x1 
    move a,x:(r3+$3a)
    move x1,x:(r3+$26)
    bra join
; --- the percussion on its partial: the drawbar's level and the percussion's by its envelope, for
;     each of the partial's two levels
percb3:
    move x:(r3+$2f),b
    move x:(r3+$33),x0
    lua (r3+$1b),r1
    move #(perca3-jump),x1 
    bra percs
perca3:
    move x:(r3+$30),b
    move x:(r3+$34),x0
    lua (r3+$1c),r1
    move #(percb4-jump),x1 
    bra percs
percb4:
    move x:(r3+$31),b
    move x:(r3+$35),x0
    lua (r3+$1f),r1
    move #(perca4-jump),x1 
    bra percs
perca4:
    move x:(r3+$32),b
    move x:(r3+$36),x0
    lua (r3+$20),r1
    move #(note-jump),x1 
percs:
    move x:(r3+$2b),y0
    mac y0,x0,b
    move x1,x:(r3+$26)
    move b,x:(r1)
    bra join
; --- a partial's step: the note by its ratio, an octave down while it is above 6 kHz
inc0:
    move #$4,x0            ;       the 16' partial: 0.5 times the note
    lua (r3+$d),r1
    move #(inc2-jump),x1 
    bra incs
inc2:
    move #$8,x0            ;       the 8' partial: 1 times the note
    lua (r3+$15),r1
    move #(inc1-jump),x1 
    bra incs
inc1:
    move #$c,x0            ;       the 5 1/3' partial: 1.5 times the note
    lua (r3+$11),r1
    move #(inc3-jump),x1 
    bra incs
inc3:
    move #$10,x0            ;       the 4' partial: 2 times the note
    lua (r3+$19),r1
    move #(inc4-jump),x1 
    bra incs
inc4:
    move #$18,x0            ;       the 2 2/3' partial: 3 times the note
    lua (r3+$1d),r1
    move #(inc5-jump),x1 
    bra incs
inc5:
    move #$20,x0            ;       the 2' partial: 4 times the note
    lua (r3+$21),r1
    move #(inc6-jump),x1 
    bra incs
inc6:
    move #$28,x0            ;       the 1 3/5' partial: 5 times the note
    lua (r3+$1),r1
    move #(inc7-jump),x1 
    bra incs
inc7:
    move #$30,x0            ;       the 1 1/3' partial: 6 times the note
    lua (r3+$5),r1
    move #(inc8-jump),x1 
    bra incs
inc8:
    move #$40,x0            ;       the 1' partial: 8 times the note
    lua (r3+$9),r1
    move #(gate-jump),x1 
incs:
    move x:(r3+$27),y0
    mpy y0,x0,a #$40,x0     ;       6 kHz
    asl #$4,a,a
    cmp x0,a
    asr a ifgt
    cmp x0,a
    asr a ifgt
    cmp x0,a
    asr a ifgt
    move x1,x:(r3+$26)
    move a,x:(r1)
join:
; --- every sample: the output, held
    move r3,a
    move x:(r3+$37),x0
    add x0,a
    move x:(r3+$25),b
    move a1,r3
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
