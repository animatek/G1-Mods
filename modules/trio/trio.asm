; Trio (G1-Mods, frame8's variant 30): three oscillators that work on each other, in the manner
; of the early home computers' sound chips. After the TRIO engine of Felucca-Engines (Leo
; Kuroshita, Hügelton Instruments; MIT), written new for this DSP, without its filter and
; without its band limiting: the steps and what they fold are the sound, as in Chip.
;   inputs 0 Master, 1 PW        output 0 Out
;   parameters 0 Wave (0..15), 1 Int2, 2 Int3 (0..48: -24..24 semitones), 3 Detune (0..50 cents),
;              4 PW, 5 Pitch, 6 Fine, 7 Level
; Audio rate. A slave oscillator: Master brings the master's step, Pitch and Fine are a ratio to
; it; oscillator 2 is Int2 above it and Detune up, oscillator 3 Int3 and Detune down. Wave picks
; one of 16 sets: each oscillator's wave and level, and what they do to each other:
;   Ring  oscillator 1 turns upside down while oscillator 3 is in the second half of its cycle
;   Sync  oscillator 2 starts again whenever oscillator 1 starts a cycle
; The waves: a saw, a pulse (PW and its input), a triangle, the saw ANDed with the triangle, the
; saw while the pulse is low, and noise (a shift register that steps sixteen times a cycle;
; oscillator 3 only). The knob's routine writes each oscillator's wave as the distance from its
; branch to the wave's code, and the levels; a set's Ring is oscillator 1's level, negative for
; oscillator 3's second half. What the three add up to goes through a high-pass at 5 Hz (a pulse
; and the gated saw have a mean) and Level.
; X data (26 words):
; [0] Pitch's ratio, [1] Fine's, halved, [2] the note's step: 2 f / 96000, [3] PW, -1..1,
; [4] where the pulse falls: PW and its input, held inside +-0.945, [5] Int3's ratio / 8,
; [6] Detune's, down, / 2, [7] oscillator 3's phase, -1..1 a cycle, [8] oscillator 1's level,
; [9] and while oscillator 3 is in its second half (Ring: the same, negative),
; [10] oscillator 3's wave, as its code's distance, [11] its level, [12] Int2's ratio / 8,
; [13] Detune's, up, / 2, [14] oscillator 2's phase, [15] oscillator 1's phase,
; [16] 1 if oscillator 1 restarts oscillator 2 (Sync), [17] oscillator 1's wave,
; [18] oscillator 2's wave, [19] its level, [20] the three, last sample, [21] 0.9997,
; [22] the output before Level, last sample, [23] Level, [24] oscillator 1's level now,
; [25] the noise's register.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop slot or
; after it.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 186 -> 167 cycles on the chip's dearest way (155 ->
; 144 as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,x0            ; @in0  x0 = the master's step
    move r3,r2
    move x:(r2)+,y0
    mpy y0,x0,a x:(r2)+,y0
    asl #$6,a,a
    move a,x0
    mpy y0,x0,a
    asl a
    move a,x0               ;       x0 = the note's step
    move x0,x:(r2)+
; --- the pulse's width: PW and four times its input, inside +-0.945
    move x:$0,a             ; @in1  PW
    asl #$2,a,a
    move x:(r2)+,y0
    add y0,a #$79,y0
    cmp y0,a
    tgt y0,a
    move #$87,y0
    cmp y0,a
    tlt y0,a
    move a,x:(r2)+
; --- oscillator 3: its step, its phase
    move x:(r2)+,y0
    mpy y0,x0,a x:(r2)+,y0
    asl #$3,a,a
    move a,x0
    mpy y0,x0,a x:(r2),x1   ;       x1 = where it was
    asl a
    add x1,a
    move a1,y0
    tfr y0,a a1,x:(r2)+     ;       a = where it is
    tst a x:(r2)+,b         ;       oscillator 1's level: another in oscillator 3's second half
    move x:(r2)+,y1
    tge y1,b
    move b,x:(r3+$18)
    move x:(r2)+,b
    move b1,r1
jump3:
    bra r1                  ;       @to w3off w3saw w3pls w3tri w3noi
w3off:
    clr a
    bra done3
w3saw:
    asr a
    bra done3
w3pls:
    move x:(r3+$4),y0
    cmp y0,a #$40,y1
    tfr y1,a
    neg a ifge
    bra done3
w3tri:
    abs a #$40,y0
    sub y0,a
    bra done3
w3noi:
    eor x1,a #$10,y1
    and y1,a                ;       sixteen times a cycle
    beq held
    move x:(r3+$19),a            ;       a 24-bit shift register steps
    lsr a #$e1,y1
    eor y1,a ifcs
    move a1,x:(r3+$19)
held:
    move x:(r3+$19),a
    asr a
done3:
    move x:(r2)+,y0
    move a,x0
    mpy y0,x0,b x:(r2)+,y0  ;       b = the three's sum
; --- oscillator 2's step and where it would be; oscillator 1's phase; Sync
    move x:(r3+$2),x0
    mpy y0,x0,a x:(r2)+,y0
    asl #$3,a,a
    move a,x1
    mpy x1,y0,a x:(r2)+,x1
    asl a
    add x1,a
    move x:(r2),x1
    tfr x1,a a1,y1          ;       y1 = oscillator 2's phase, if it is not restarted
    add x0,a
    move a1,x0
    tfr x0,a a1,x:(r2)+
    cmp x1,a x:(r2)+,a      ;       less than it was: oscillator 1 began a cycle
    clr a ifge
    tst a #$80,x1
    tfr y1,a
    tne x1,a                ;       and with Sync oscillator 2 begins one: -1
    move a1,x:(r3+$e)
    move x:(r2)+,a
    move a1,r1
    tfr x0,a
jump1:
    bra r1                  ;       @to w1saw w1pls w1tri w1st w1ps
w1saw:
    asr a
    bra done1
w1pls:
    move x:(r3+$4),y0
    cmp y0,a #$40,y1
    tfr y1,a
    neg a ifge
    bra done1
w1tri:
    abs a #$40,y0
    sub y0,a
    bra done1
w1st:
    move #$80,y1
    eor y1,a                ;       the phase as 24 bits from 0: the saw
    move #$10,y1
    move a1,x0
    not a ifmi
    asl a                   ;       the triangle
    and x0,a
    lsr a
    move a1,y0
    tfr y0,a
    sub y1,a
    bra done1
w1ps:
    asr a a,x0
    asr a #$20,y1
    add y1,a                ;       the saw, 0 to 1/2
    move x:(r3+$4),y0
    tfr x0,a a,y1
    cmp y0,a
    tfr y1,a
    clr a iflt              ;       nothing while the pulse is high
done1:
    move x:(r3+$18),y0
    move a,x0
    mac y0,x0,b x:(r2)+,a
    move a1,r1
    move x:(r3+$e),x0
    tfr x0,a
jump2:
    bra r1                  ;       @to w2off w2saw w2pls w2tri w2st w2ps
w2off:
    clr a
    bra done2
w2saw:
    asr a
    bra done2
w2pls:
    move x:(r3+$4),y0
    cmp y0,a #$40,y1
    tfr y1,a
    neg a ifge
    bra done2
w2tri:
    abs a #$40,y0
    sub y0,a
    bra done2
w2st:
    move #$80,y1
    eor y1,a                ;       the phase as 24 bits from 0: the saw
    move #$10,y1
    move a1,x0
    not a ifmi
    asl a                   ;       the triangle
    and x0,a
    lsr a
    move a1,y0
    tfr y0,a
    sub y1,a
    bra done2
w2ps:
    asr a a,x0
    asr a #$20,y1
    add y1,a                ;       the saw, 0 to 1/2
    move x:(r3+$4),y0
    tfr x0,a a,y1
    cmp y0,a
    tfr y1,a
    clr a iflt              ;       nothing while the pulse is high
done2:
    move x:(r2)+,y0
    move a,x0
    mac y0,x0,b
; --- a high-pass at 5 Hz, Level
    move x:(r2),x0
    move b,x:(r2)+
    sub x0,b x:(r2)+,y0
    move x:(r2),x0
    mac y0,x0,b
    lua (r3+$1a),r3
    move b,x:(r2)+
    move b,x0
    move x:(r2)+,y0
    mpy y0,x0,b
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
