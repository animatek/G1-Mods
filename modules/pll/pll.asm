; PLL (G1-Mods, frame8's variant 41): a phase-locked loop that gives a master: it chases the
; pitch of whatever comes into In, and any slave oscillator on its Mst output follows it.
;   inputs 0 In, 1 CV (Rate)        output 0 Mst
;   parameters 0 Rate
; Audio rate. An inner oscillator (an NCO: its phase P goes up by H each sample and wraps by
; itself, a cycle a word of 2) runs at the frequency the output gives: the master's increment,
; as a MasterOsc's is, T = 2 H (a slave plays f = T * 96000 / 4). At each rising edge of In (the
; last value below 0, this one 0 or more) it is compared with the input:
; - it wrapped once since the last edge: the error e is the phase P itself (0 is in step);
; - it did not wrap: it is too slow, e = -1; it wrapped twice or more: too fast, e = +1
;   (a frequency detector, so it finds the pitch from anywhere, not only near it).
; Then P -= g e (the phase pulled toward the edge) and H -= (g^2 / 4) e H (the frequency, by a
; share of itself: the same speed in the pitch at any pitch), g = Rate + 4 CV (0..1); with g
; for one and g^2 / 4 for the other the loop is damped (about 0.7) at every Rate. At 0 it holds
; its pitch. H is held between 10 Hz and 8 kHz. The LED is lit when the last edge came after
; one wrap: locked, or nearly (it flickers while the loop slips).
; In goes through three one-pole low-passes at a third of the NCO's pitch (each pole's c is H)
; before its edges are looked for, and the edges are the second's less the third's: two poles
; down and one up, a band that has no DC and falls 12 dB an octave above, so that a bright wave,
; an FM spectrum or a synced wave, which cross zero many times a cycle or not at all, give the
; fundamental's edges; the filters follow the NCO as it moves.
; X data (12 words): [0] P, [1] H, [2] one wrap (1/8), [3] the wraps since the last edge (kept,
; in eighths, saturating), [4] [5] [6] the low-passes, [7] the band's last value, [8] Rate,
; [9] the LED, [10] H's least, [11] its most. The common way reads [0]-[8] in order through
; (r3)+; an edge's way the rest by displacement, so both reach the lua at r3 + 9.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

    move x:$0,x0            ; @in0  x0 = In
    move x:(r3)+,b          ;       P
    move x:(r3)+,y1         ;       y1 = H
    tfr b,a
    add y1,a                ;       a1 = P + H, wrapped
    move a1,x1              ;       x1 = P
    cmp x1,b  x:(r3)+,y0    ;       the old P above the new: a wrap; y0 = one wrap
    move x:(r3)+,b
    add y0,b ifgt           ;       the wraps, counted
    move x1,x:(r3-$4)
    move b,x:(r3-$1)        ;       (limited: it stops at the most)
; --- In through three one-pole low-passes at a third of the NCO's pitch (c = H); the edges are the
;     second's less the third's, the fundamental's, not a bright wave's or an FM spectrum's
    move x:(r3)+,a          ;       the first
    tfr x0,b
    sub a,b
    move b,x0
    mac x0,y1,a
    move a,x:(r3-$1)
    move x:(r3)+,b          ;       the second
    sub b,a
    move a,x0
    mac x0,y1,b
    move b,x:(r3-$1)
    move x:(r3)+,a          ;       the third
    sub a,b                 ;       b = the second less the third: band-passed, no DC
    move b,x0
    mac x0,y1,a
    move a,x:(r3-$1)
    tfr b,a
    move x:(r3)+,x0         ;       its last value
    move a1,x:(r3-$1)
    not a
    and x0,a  x:(r3)+,x0    ;       negative: an edge; x0 = Rate
    bpl done
; --- an edge: e from the wraps
    move x:(r3-$6),b        ;       the wraps
    cmp y0,b
    move x1,a               ;       one: e = P
    move #$80,y0
    tlt y0,a                ;       none: e = -1
    move #$7f,y0
    tgt y0,a                ;       two or more: e = +1
    move #$0,b
    teq y0,b
    move b1,x:(r3)          ;       the LED: lit after one wrap
; --- g = Rate + 4 CV, 0..1
    move x:$0,b             ; @in1  CV
    asl #$2,b,b
    add x0,b
    clr b iflt
    move a1,y0              ;       y0 = e
    move b,x0               ;       x0 = g (limited to 1)
; --- the phase pulled: P -= g e
    move x1,a
    mac -y0,x0,a
    move a1,x:(r3-$9)
; --- the frequency: H -= (g^2 / 4) e H, held between its least and its most
    mpy x0,x0,a
    asr #$2,a,a
    move a,x1
    mpy x1,y0,a             ;       (g^2 / 4) e
    move a,x0
    move y1,a
    mac -x0,y1,a
    move x:(r3+$1),y0       ;       the least
    cmp y0,a
    tlt y0,a
    move x:(r3+$2),y0       ;       the most
    cmp y0,a
    tgt y0,a
    move a,y1
    move a1,x:(r3-$8)       ;       H
    clr b
    move b1,x:(r3-$6)       ;       no wraps since this edge
done:
    lua (r3+$3),r3          ;       r3 -> past the data
    move y1,b
    asl b                   ;       T = 2 H, a master's increment
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Mst
