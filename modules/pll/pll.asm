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
; A cycle an instruction, and the sample with an edge is the one that is charged (50; 91 before
; 2026-12-15, the same words out):
; - the filters first, the NCO after the edge is known: with an edge its new P and its wraps are
;   still in a and b when the detector wants them, and without one they are written by the three
;   instructions that end the sample (that way jumps, the edge's falls through);
; - the wraps are counted in H's own unit (a wrap adds H, an edge compares with H: H only changes at
;   an edge, where the count starts again), and a wrap is the add's extension bit (ifes);
; - a word read and then written stays under its pointer meanwhile, the low-passes by turns in X
;   and in Y, so each is read, and the one before it written, in an instruction that computes;
; - the LED's word is the count less one wrap: lit when it is 0 (its routine tests that).
; X data (7 words), in the order the code meets them: [0] the second low-pass, [1] the band's last
; value, [2] Rate, [3] P, [4] the LED (0: lit), [5] H's most, [6] H (read first, by displacement:
; an edge writes it last, under the pointer).
; Y data (4 words): [0] the first low-pass, [1] the third, [2] the wraps since the last edge, in
; H's unit (kept, saturating), [3] H's least.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 62 -> 60 cycles on the chip's dearest way (50 as
; G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,x0            ; @in0  x0 = In
    tfr x0,a  y:(r4),b      ;       b = the first
; --- In through three one-pole low-passes at a third of the NCO's pitch (c = H); the edges are the
;     second's less the third's, the fundamental's, not a bright wave's or an FM spectrum's
    sub b,a
    move x:(r3+$6),x1       ;       x1 = H
    move a,x0
    mac x1,x0,b  x:(r3),a   ;       a = the second
    sub a,b  b,y:(r4)+      ;       the first kept (b before the sub)
    move b,x0
    mac x1,x0,a  y:(r4),b   ;       b = the third
    sub b,a  a,x:(r3)+      ;       the second kept; a = the second less the third: band-passed, no DC
    move a,x0
    mac x1,x0,b  x:(r3),y0  ;       y0 = the band's last value
    not a  a1,x:(r3)+       ;       the band's kept (a1 before the not)
    and y0,a  x:(r3)+,x0 b,y:(r4)+  ;  negative: an edge; x0 = Rate; the third kept
    move x:(r3)+,a y:(r4),b ;       a = P, b = the wraps (r3 at the LED)
    bmi edge
; --- no edge: the NCO, P += H, a wrap counted
    add x1,a  x:(r3)-,x0    ;       (r3 back at P)
    add x1,b ifes
    tfr x1,a  a1,x:(r3)+    ;       P kept (a1 before the tfr), wrapped; a = H
    move x:(r3)+,x0 b,y:(r4)+  ;    the wraps kept (limited: they stop at the most)
    move x:(r3)+,x0 y:(r4)+,y0 ;    r3 at H, r4 past the data
    bra dbl
; --- an edge: the NCO; e from the wraps
edge:
    add x1,a  #$80,y0       ;       a1 = P + H, wrapped
    add x1,b ifes
    sub x1,b  #$7f,y1       ;       the wraps less one: below 0 none, 0 one, above 0 two or more
    move b1,x:(r3)-         ;       the LED: lit at 0, after one wrap (r3 back at P)
    move a1,b               ;       one: e = P
    tlt y0,b                ;       none: e = -1
    tgt y1,b                ;       two or more: e = +1
    move b1,y0              ;       y0 = e
; --- g = Rate + 4 CV, 0..1
    move x:$0,b             ; @in1  CV
    asl #$2,b,b
    add x0,b  #$0,y1
    clr b iflt
    move b,x0               ;       x0 = g (limited to 1)
; --- the phase pulled: P -= g e
    mac -y0,x0,a  y1,y:(r4)+ ;      no wraps since this edge
; --- the frequency: H -= (g^2 / 4) e H, held between its least and its most
    mpy x0,x0,b  a1,x:(r3)+ ;       P kept
    asr #$2,b,b
    move b,x0
    mpy y0,x0,b  x:(r3)+,x0 y:(r4)+,y0  ;  (g^2 / 4) e; y0 = the least (r3 past the LED)
    tfr x1,a  x:(r3)+,y1    ;       y1 = the most
    move b,x0
    mac -x1,x0,a
    cmp y0,a
    tlt y0,a
    cmp y1,a
    tgt y1,a
    move a,x1
    tfr x1,a  x1,x:(r3)     ;       H kept
dbl:
    asl a  x:(r3)+,x0       ;       T = 2 H, a master's increment; r3 -> past the data
    nop                     ;       the next module's word 0 goes here
    move a,x:$0             ; @out0 Mst
