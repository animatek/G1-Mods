; TZFM (G1-Mods, frame8's variant 2): a through-zero FM oscillator, a sine, with hard sync.
;   inputs 0 Master, 1 CV, 2 FM, 3 Sync        output 0 Out
;   parameters 0 Pitch, 1 Fine, 2 Index, 3 CV amt, 4 Feedback
; Audio rate. A slave oscillator: Master brings the master's increment (a MasterOsc's; E4's,
; 329.6 Hz, when nothing is plugged in), Pitch and Fine are a ratio to it (their routines send
; 2^((v - 64) / 12) as 8.16 and 2^((v - 64) / 1200) / 2, so the code only multiplies). FM is
; linear and goes through zero: the increment is inc (1 + 32 m), m = FM * (Index + CV amt * CV
; * 4) / 2, so it turns negative and the phase runs backwards. The phase is the whole word (one
; cycle, wrapping by itself). Sync: a rising edge there (the last value below 0, this one 0 or
; more) starts the cycle again (the phase 0); with nothing plugged in it reads 0 and has none.
; Feedback adds a quarter of the last output to the phase, a sine towards a saw. The sine is the
; parabola 4 p (1 - |p|), corrected by 0.225 (s |s| - s).
; A cycle an instruction, so as few as the sums need (44; 60 before 2026-12-15, the same words out):
; - every word of data is read or written in the parallel move of an instruction that computes, and so
;   are CV, FM and Sync (the OS puts an input's address into the word and leaves its low byte, the
;   instruction, alone, as in Clavia's own modules);
; - a word that is read and then written stays under its pointer meanwhile, (r3) then (r3)+, where a
;   move by displacement is 2 cycles: Sync's last value and the last output in X, the phase in Y, with
;   the two constants behind it, so that X and Y each go on while the other waits;
; - Index and CV amt come halved and Feedback quartered from their routines (the knob's value is 16
;   bits under the word's top, so nothing is lost), which was a shift each here.
; X data (7 words), in the order the code meets them: [0] Pitch's ratio, [1] Fine's, [2] CV amt / 2,
; [3] Index / 2, [4] Sync's last value, [5] Feedback / 4, [6] the last output, at full scale.
; Y data (3 words): [0] the phase, [1] 1 ($7FFFFF), [2] 0.225.
; Word 0 runs in the previous module's nop slot (no a or b); there are no branches.

; Stalls (2026-12-16, tools/dspspace.py; NOTES.md, "Pipeline stalls"): the instructions and their moves stand so that
; a move does not read an accumulator in the instruction after the one that computed it, nor an address form from a
; register just written, wherever another order computes the same: 56 -> 52 cycles on the chip's dearest way (44 -> 43
; as G1-Emu counts). A comment's part about a word that moved may stand a line off.

    move x:$0,x0            ; @in0  x0 = the master's increment
    move x:(r3)+,y0         ;       Pitch's ratio
    mpy y0,x0,a  x:(r3)+,y0 ;       Fine's, halved
    asl #$6,a,a
    move a,x0
    mpy y0,x0,a  x:(r3)+,x0 ;       x0 = CV amt / 2
    asl a  x:$0,b           ; @in1  b = CV
    asl #$2,b,b
; --- m = FM * (Index + CV amt * CV * 4) / 2
    clr b ifmi              ;       below 0: 0 (the shift leaves the sign in N)
    move a,x1               ;       x1 = inc
    move b,y1
    mpy x0,y1,a  x:(r3)+,b  ;       b = Index / 2
    add a,b  x:$0,y0        ; @in2  y0 = FM
    move b,x0
    mpy y0,x0,a  x:$0,b     ; @in3  m; b = Sync
    move a,y0
    mpy x1,y0,a  x:(r3),y0  ;       inc m; y0 = Sync's last value
    asl #$5,a,a
    add x1,a  b1,x:(r3)+    ;       inc (1 + 32 m): through zero; Sync's value kept
; --- the phase, wrapping in a1; a rising edge at Sync starts it again
    not b  y:(r4),x0        ;       x0 = the phase
    add x0,a  x:(r3)+,x1    ;       x1 = Feedback / 4
    and y0,b  x:(r3),y1     ;       negative: an edge; y1 = the last output
    clr a ifmi
    move a1,b
; --- feedback: p = the phase + the last output / 4 * Feedback
    mac y1,x1,b  a1,y:(r4)+ ;       the phase kept
    move b1,x0              ;       x0 = p, -1..1 one cycle
; --- the sine: s = 4 p (1 - |p|), s += 0.225 (s |s| - s)
    move x0,a
    abs a  y:(r4)+,b        ;       b = 1
    sub a,b                 ;       1 - |p|
    move b,y0
    mpy y0,x0,a
    asl #$2,a,a             ;       s
    abs a a,x0
    move a,y0
    mpy y0,x0,a             ;       s |s|
    sub x0,a  y:(r4)+,y1    ;       y1 = 0.225
    move a,x1
    mpy y1,x1,a
    add x0,a
    asr #$2,a,b             ;       an oscillator's level: a quarter of the word
    move a,x:(r3)+          ;       the last output, at full scale
    nop                     ;       the next module's word 0 goes here
    move b,x:$0             ; @out0 Out
