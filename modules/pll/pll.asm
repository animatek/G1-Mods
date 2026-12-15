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
; In is low-passed twice before its edges are looked for, at a third of the NCO's pitch (each
; pole's c is H), so that a bright wave or an FM spectrum, which cross zero many times a cycle,
; give the fundamental's edges; the filters follow the NCO as it moves.
; X data (11 words): [0] P, [1] H, [2] one wrap (1/8), [3] the wraps since the last edge (kept,
; in eighths, saturating), [4] [5] the low-passes, [6] In's last value (low-passed), [7] Rate,
; [8] the LED, [9] H's least, [10] its most. The common way reads [0]-[7] in order through
; (r3)+; an edge's way the rest by displacement, so both reach the lua at r3 + 8.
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
; --- In through two one-pole low-passes at a third of the NCO's pitch (c = H): the edges are the
;     fundamental's, not a bright wave's or an FM spectrum's
    move x:(r3)+,a          ;       the first
    tfr x0,b
    sub a,b
    move b,x0
    mac x0,y1,a
    move a,x:(r3-$1)
    move x:(r3)+,b          ;       the second
    sub b,a
    move a,x0
    mac x0,y1,b             ;       b = In, low-passed
    move b,x:(r3-$1)
    move x:(r3)+,x0         ;       In's last value
    move b1,x:(r3-$1)
    not b
    and x0,b  x:(r3)+,x0    ;       negative: an edge; x0 = Rate
    bpl done
; --- an edge: e from the wraps
    move x:(r3-$5),b        ;       the wraps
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
    move a1,x:(r3-$8)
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
    move a1,x:(r3-$7)       ;       H
    clr b
    move b1,x:(r3-$5)       ;       no wraps since this edge
done:
    lua (r3+$3),r3          ;       r3 -> past the data
    move y1,b
    asl b                   ;       T = 2 H, a master's increment
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Mst
