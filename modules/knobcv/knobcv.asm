; KnobCV (G1-Mods, frame8's variant 38): a CV that turns a knob. Control rate.
;   input 0 In        output 0 In thru        parameters 0 Knob (68k only), 1 Amount
; The parameter the panel's knob Knob is assigned to (the patch's knob map: Assign on the G1, the
; knobs' window in the editor) follows In, around the value it has: the value in the patch is
; left as it is, and the parameter is given that value and In's share of its range, Amount of it.
; The DSP changes no parameter: it leaves one word for the 68k, which reads it from the OS's main
; loop and gives the parameter its new value as a knob's turn does, without storing it
; (knobcv_poll.s). The word is In times Amount in 127ths of the parameter's range, a whole
; number, -127..127 in its low byte: In at +64 units and Amount at 127 is the whole range up. Bit
; 8 of the word says that the module is new: it is set for the first half second after the patch
; is loaded (a count of ticks that starts at 0 with the module's data). A patch loaded again puts
; every parameter at its own value without the 68k's side knowing; when the bit goes out it gives
; the parameter its value again.
; X data (7 words): [0] the word for the 68k, [1] Amount, a fraction, [2] Knob (written by its
; routine; the 68k reads it from the module's record), [3] the ticks since the module's data was
; set up, 12,000 at most, [4] 12,000, [5] $FF, [6] $100.
; Word 0 runs in the previous module's nop slot (no a or b); no branch lands on the nop or after it.
; What is written after the nop comes from b: the next module's word 0, which runs in between, may
; write any register but a and b.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 38 -> 36 cycles on the chip's dearest way (32 -> 31
; as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,y1            ; @in0  y1 = In
    move x:(r3+$1),x0       ;       x0 = Amount
    mpy x0,y1,a             ;       In times Amount: a quarter is the whole range
    asr #$e,a,a             ;       a1 = that in 127ths, rounded down
    move x:(r3+$5),x1
    and x1,a                ;       its low byte
    move x:(r3+$3),b
    move x:(r3+$4),x1
    cmp x1,b
    bge old
    add #<$1,b              ;       new: a tick more,
    move x:(r3+$6),x1
    move b1,x:(r3+$3)
    move a1,b
    add x1,b                ;       and bit 8 says so
    move b1,a1
old:
    tfr y1,b a1,x:(r3)      ;       the word for the 68k; In, kept where the next module's word 0 leaves it
    lua (r3+$7),r3          ;       r3 -> past the data
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 In thru
